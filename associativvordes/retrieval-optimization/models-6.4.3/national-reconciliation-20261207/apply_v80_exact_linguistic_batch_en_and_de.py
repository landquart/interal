#!/usr/bin/env python3
"""Replay reviewed English source roles and limits already present in the frozen dictionary."""
import argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from html import unescape
from html.parser import HTMLParser
import zipfile
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH
from reconcile_national_formation import canon,digest,require
T='stage643_v80_exact_linguistic_batch_en_and_de'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
CACHE='c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac'
PACK={
'exact-shared-source-roles.jsonl':('c9e3796b0644655cb9984c5f6943e20a65f82d5b520cddd861d12a22849a2bcc',{'less':6,'cond':6},'exact_documentary_first_formative_and_reading','documented_exact_original_first_formative_and_reading'),
'shared-source-contrast-holds.jsonl':('98be08f8b2d8dae21d3e7f62d5b527f191283c4af2a6d938996c787a26162be6',{'less':15,'cond':13},'documented_earliest_formative_separate_semantic_branch','hold_exact_first_formative_distinct_semantic_branch'),
'shared-source-uncertainty-holds.jsonl':('10456c925431b9e5b3f7194a78887e3a05ec9ad1cad2a205d87b57b5d4cc96f1',{'less':5,'cond':4},'held_exact_reading_or_formation_limit','hold_exact_original_reading_or_first_formative')}
MARK={'ahd-factitious.html':'From Latin factīcius','ahd-fetish.html':'from Portuguese feitiço','ahd-affect.html':'ad-, ad- + facere','ahd-effect.html':'ex-, ex- + facere','ahd-pedal.html':'from Latin pedālis','ahd-pedestrian.html':'From Latin pedester','ahd-constrict.html':'Latin cōnstringere'}
MODELS={f'stage643:model:{m}' for m in ['fac:en:latin-pivot:facticius','fac:en:prefix:direction:ad','fac:en:prefix:out:ex','ped:en:latin-pivot:pedalis','ped:en:latin-pivot:pedester','sign:en:latin-pivot:signo','strig:en:prefix:together:con']}
SAL='stage643:model:sal:de:prefix:direction:in'
DE='70e7a062bbca14966720dc635e1b804b7dcc626a3e333f1b6229953bbb27cbb3'
class Text(HTMLParser):
 def handle_data(self,d):self.a.append(d)
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(root,proof,prev,out,lane,base):
 require(not out.exists() and digest(prev)==base,'reviewed lane preimage drift')
 h=root/'national'; f=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
 require(digest(f)==CACHE,'immutable exact source cache drift')
 live=h/'active-handoff-v79'/lane
 ranks={sha(b.rstrip(b'\n')):json.loads(b) for b in gzip.open(live/f'{lane}-exact-recorded-competition.jsonl.gz','rb')}
 rank0=h/'active-handoff-v78'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rrh=digest(rank0)
 active={x['lexeme']:x for x in map(json.loads,gzip.open(live/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz','rb')) if x['language']=='en'}
 p={}; sizes={}
 for name,(hs,n,role,c) in PACK.items():
  g=proof/name; require(digest(g)==hs,'reviewed exact scope packet drift')
  rows=[r for r in map(json.loads,g.read_bytes().splitlines()) if r['lane']==lane]
  require(len(rows)==n[lane] and all(r['role']==role for r in rows),'scope cardinality changed')
  for x in rows:
   if x['model'].split(':')[2]=='reg':
    require(x.get('modern_shape_case_stays_open'),'royal-form issue implicitly decided')
   key=x['model'],x['reference'],x['source_sense'] or f'line:{x["source_line"]}:slot:{x["source_slot"]}'
   require(key not in p,'duplicated same comparator-reading')
   if x.get('modern_shape_case_stays_open') and role=='exact_documentary_first_formative_and_reading':
    use='hold_exact_historical_reg_form_modern_non_deformation_unresolved'
   else:use=c
   p[key]=(x,use)
  sizes[name]=n[lane]
 X={v['source_line'] for v,c in p.values()}
 loci={v['line']:v for v in map(json.loads,gzip.open(f,'rb')) if v['line'] in X}
 require(set(loci)==X,'not every exact original physical row recovered')
 docs={}; checked={}; done=[]
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  cols={t:[a[1] for a in db.execute('pragma table_info('+t+')')] for t in ledgers}
  require(all(len(c)==4 and all(k.isidentifier() for k in c) for c in cols.values()),'unexpected old evidence schema')
  for k,(x,c) in sorted(p.items()):
   m,ref,key=k; w=x['word'];pos=x['pos']; z=loci[x['source_line']]
   require(m in MODELS and x['language']=='en' and ref==w+'\t'+pos and x['no_rank_frequency_admission_or_bare_change'],'rank scope widened')
   b=base64.b64decode(z['raw_base64'],validate=True); j=json.loads(b); s=j['senses'][x['source_slot']]
   require((z['raw_sha256'],sha(b),x['source_edition'],j['lang_code'],j['word'],j['pos'],s.get('id'),s.get('glosses'),j.get('etymology_text'))==
       (x['source_hash'],x['source_hash'],ED,'en',w,pos,x['source_sense'],x['source_glosses'],x['literal_formation']),
         'original physical source slot drift')
   a=x['independent_base_proof']
   if 'physical_source_path' not in a:
    require(m=='stage643:model:sign:en:latin-pivot:signo' and a['url']=='https://dsl.ac.uk/entry/dost/saine' and c.startswith('hold_'),'unverified independent authority')
   else:
    n=Path(a['physical_source_path']).name; c0=MARK[n];f0=proof/'primary'/n
    if n not in docs:
     require(a['physical_source_path']=='primary/'+n and digest(f0)==a['blob_sha256'],'independent original dictionary blob drift')
     docs[n]=re.sub(r'\s+',' ',unescape(re.sub(r'<[^<>]*>','',f0.read_text())))
    i=a['normalized_character_offset'];require(docs[n][i:i+len(c0)]==c0 and sha(c0.encode())==a['span_utf8_sha256'],'original dictionary span drift')
   if w in ('fetishize','fetishization'):
    require(c.startswith('hold_') and not db.execute("select 1 from binding where membership_id='et11:membership:1127'").fetchone(),
            'the owner-excluded archive anchor was accidentally promoted')
   a=x['active_archive_anchor']; aa=active[a['lexeme']]; z=a['scope'],a['sense'],m
   if z not in checked:
    v,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',z).fetchone()
    checked[z]=v
   v=checked[z]; j=json.loads(v)
   require({'scope':a['scope'],'sense':a['sense'],'model':m} in aa['live_scopes'] and sha(canon(aa).encode())==a['active_record_sha256'] and
       sha(v.encode())==a['archive_body_sha256'] and (j['gloss'],j['documented_first_component'])==(a['gloss'],a['first']),
       'current archived exact role drift')
   g=x['rank_guards']['78']; d=ranks[g['exact_record_sha256']]
   require(g['rank_view_sha256']==rrh and (d['language'],d['model'],d['ref'],d['rank_ordinal'],d['pool_sha256'],d['kind'],d['proof_links'])==
       ('en',m,ref,g['rank_ordinal'],g['pool_sha256'],'external',[]),'current exact comparator or proof changed')
   pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(pp.encode())==d['pool_sha256'] and json.loads(pp)['recorded_competitors'][d['rank_ordinal']]==
       ['external',ref,d['old_F_upper'],d['current_F_upper']],'actual stored comparator differs')
   for t,cx in cols.items():require(not db.execute('select 1 from '+t+' where '+' and '.join(a0+'=?'for a0 in cx[:3]),k).fetchone(),'scope already in exact ledger')
   done.append((*k,canon(dict(lane=lane,language='en',word=w,pos=pos,classification=c,rank_changed=False,
       frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x))))
  # Exact German branch guards reuse the existing leaf sense only. A
  # recorded fallible ancestry does not permit admission or model removal.
  df=proof/'v80-de-sal-exact-model-guards.jsonl'
  tri=h/'v69-triage/all-exact-source-limit-triage.jsonl.gz'
  require(digest(df)==DE and digest(tri)=='4587c42b6dc009729beb258dfb87f41142389487a126dd1bee67353502954bd3' and
          digest(root/'et11.zip')==ARCH,'German immutable review input drift')
  ds=[v for v in map(json.loads,df.read_bytes().splitlines()) if v['lane']==lane]
  require(len(ds)==6,'German six-head coverage not present')
  with zipfile.ZipFile(root/'et11.zip') as ar:
   aa=ds[0]['active_leaf_scope']; row=next(b for i,b in enumerate(ar.open(aa['archive_path']),1) if i==aa['line'])
   jj=json.loads(row);require(sha(row)==aa['raw_sha256'] and (jj['id'],jj['gloss'])==(aa['id'],aa['gloss']),'source SAL active archival scope drift')
  raw,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?',(aa['id'],SAL)).fetchone()
  require(json.loads(raw)['gloss']==aa['gloss'],'German active leaf sense differs')
  pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(SAL,)).fetchone()
  pool=json.loads(pp)['recorded_competitors']; ph=sha(pp.encode())
  old=h/'active-handoff-v77'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  oline=gzip.open(old,'rb').readlines(); oh=digest(old)
  ix={z['source_physical']['triage_line'] for z in ds if z['source_physical']}
  with gzip.open(tri,'rb') as f3: tr={i:b for i,b in enumerate(f3,1) if i in ix}
  salt_docs={}
  for z in ds:
   w=z['word'];ref=z['ref'];rg=z['rank_pin'];b=oline[rg['line']-1];o=json.loads(b)
   require(z['model']==SAL and ref==w+'\tnoun' and z['active_leaf_scope']==aa and rg['sha256']==oh and sha(b)==rg['raw_sha256'] and
       (o['lane'],o['ref'],o['rank_ordinal'],o['pool_sha256'],o['current_F_upper'])==(lane,ref,z['rank_ordinal'],ph,z['current_F_upper']) and
       z['exact_recorded_pool_sha256']==ph and pool[z['rank_ordinal']]==['external',ref,o['old_F_upper'],o['current_F_upper']]
       and all(z[k] for k in ('conditional_competition_guard_only','no_unconditional_wrong_model_or_rank_exclusion','no_sal_membership_changes')),
       'typed German comparator or safety guard changed')
   if x:=z['source_physical']:
    raw=tr[x['triage_line']];p0=json.loads(raw)
    require(sha(raw)==x['triage_row_sha256'] and (p0['language'],p0['word'],p0['pos'],p0['source_coverage'])==
       ('de',w,'noun',x['physical_sources']),'exact native German source scope drift')
   for p0 in z['source_list']:
    n=Path(p0['path']).name;f0=proof/'source'/n
    require(p0['path']=='source/'+n and digest(f0)==p0['sha256'],'German original authority changed')
    if n not in salt_docs:
     t0=Text();t0.a=[];t0.feed(f0.read_text(errors='replace'));salt_docs[n]=' '.join(' '.join(t0.a).split())
    require(all(t0 in salt_docs[n] for t0 in p0['exact_markers']),'German original source marker absent')
   key='external-original:'+sha(canon([w,'noun',z['source_list'][-1]['sha256'],z['same_base_sense_status']]).encode())
   k=SAL,ref,key
   for t,cx in cols.items():require(not db.execute('select 1 from '+t+' where '+' and '.join(a0+'=?'for a0 in cx[:3]),k).fetchone(),'scope already in exact ledger')
   done.append((*k,canon(dict(lane=lane,language='de',word=w,pos='noun',classification='hold_exact_salat_donor_or_sense_branch',
       rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=z))))
 require(len(done)=={'less':32,'cond':29}[lane],'reviewed total lane scope count changed')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',done)
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(done),rank_or_membership_changed=False,files=sizes)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--base-hash',required=True);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash)))
