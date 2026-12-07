#!/usr/bin/env python3
"""Replay reviewed English source roles and limits already present in the frozen dictionary."""
import argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v79_exact_reused_english_reading_cohorts'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
CACHE='c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac'
PACK={
'exact-shared-source-roles.jsonl':('f4a1add6d54c9c847e180817e2f68b82a3c3b9c3410b56a7263045064ef9e1b6',8,'exact_documentary_first_formative_and_reading','documented_exact_original_first_formative_and_reading'),
'shared-source-contrast-holds.jsonl':('84c24c8a8103345d68b9e7e052446d5ad6e660c8aa2233b4c9e53c8ef69eff52',38,'documented_earliest_formative_separate_semantic_branch','hold_exact_first_formative_distinct_semantic_branch'),
'shared-source-uncertainty-holds.jsonl':('d7883e16521e21a555ca97b0d09b1d50bedd884a6b22ad775126c5501e3daac4',6,'held_exact_reading_or_formation_limit','hold_exact_original_reading_or_first_formative'),
'exact-english-replacement-guards.jsonl':('46f6fe1e32bd23d3612b17c20d8311c65c0ed78bffa3534f82a6eaf505141294',2,'exact_formative_guard_no_whole_comparator_closure','hold_exact_replacement_without_whole_comparator_closure')}
MARK={'ahd-animal.html':'neuter of animālis','ahd-respect.html':'re-, re- + specere','ahd-royal.html':'from Latin rēgālis, from rēx, rēg-',
      'ahd-extrapolate.html':'EXTRA- + (INTER)POLATE'}
MODELS={'stage643:model:anim:en:latin-pivot:animalis','stage643:model:spec:en:prefix:back:re',
        'stage643:model:reg:en:latin-pivot:regalis','stage643:model:inter:en:latin-pivot:interpolo'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(root,proof,prev,out,lane,base):
 require(not out.exists() and digest(prev)==base,'reviewed lane preimage drift')
 h=root/'national'; f=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
 require(digest(f)==CACHE,'immutable exact source cache drift')
 live=h/'active-handoff-v78'/lane
 ranks={sha(b.rstrip(b'\n')):json.loads(b) for b in gzip.open(live/f'{lane}-exact-recorded-competition.jsonl.gz','rb')}
 rank0=h/'active-handoff-v76'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rrh=digest(rank0)
 active={x['lexeme']:x for x in map(json.loads,gzip.open(live/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz','rb')) if x['language']=='en'}
 p={}; sizes={}
 for name,(hs,n,role,c) in PACK.items():
  g=proof/name; require(digest(g)==hs,'reviewed exact scope packet drift')
  rows=[r for r in map(json.loads,g.read_bytes().splitlines()) if r['lane']==lane]
  require(len(rows)==n and all(r['role']==role for r in rows),'scope cardinality changed')
  for x in rows:
   if x['model'].split(':')[2]=='reg':
    require(x.get('modern_shape_case_stays_open'),'royal-form issue implicitly decided')
   key=x['model'],x['reference'],x['source_sense'] or f'line:{x["source_line"]}:slot:{x["source_slot"]}'
   require(key not in p,'duplicated same comparator-reading')
   if x.get('modern_shape_case_stays_open') and role=='exact_documentary_first_formative_and_reading':
    use='hold_exact_historical_reg_form_modern_non_deformation_unresolved'
   else:use=c
   p[key]=(x,use)
  sizes[name]=n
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
   a=x['independent_base_proof']; n=Path(a['physical_source_path']).name; c0=MARK[n]
   f0=proof/'primary'/n
   if n not in docs:
    require(a['physical_source_path']=='primary/'+n and digest(f0)==a['blob_sha256'],'independent original dictionary blob drift')
    docs[n]=re.sub(r'\s+',' ',unescape(re.sub(r'<[^<>]*>','',f0.read_text())))
   i=a['normalized_character_offset'];require(docs[n][i:i+len(c0)]==c0 and sha(c0.encode())==a['span_utf8_sha256'],'original dictionary span drift')
   a=x['active_archive_anchor']; aa=active[a['lexeme']]; z=a['scope'],a['sense'],m
   if z not in checked:
    v,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',z).fetchone()
    checked[z]=v
   v=checked[z]; j=json.loads(v)
   require({'scope':a['scope'],'sense':a['sense'],'model':m} in aa['live_scopes'] and sha(canon(aa).encode())==a['active_record_sha256'] and
       sha(v.encode())==a['archive_body_sha256'] and (j['gloss'],j['documented_first_component'])==(a['gloss'],a['first']),
       'current archived exact role drift')
   g=x['rank_guards']['76']; d=ranks[g['exact_record_sha256']]
   require(g['rank_view_sha256']==rrh and (d['language'],d['model'],d['ref'],d['rank_ordinal'],d['pool_sha256'],d['kind'],d['proof_links'])==
       ('en',m,ref,g['rank_ordinal'],g['pool_sha256'],'external',[]),'current exact comparator or proof changed')
   pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(pp.encode())==d['pool_sha256'] and json.loads(pp)['recorded_competitors'][d['rank_ordinal']]==
       ['external',ref,d['old_F_upper'],d['current_F_upper']],'actual stored comparator differs')
   for t,cx in cols.items():require(not db.execute('select 1 from '+t+' where '+' and '.join(a0+'=?'for a0 in cx[:3]),k).fetchone(),'scope already in exact ledger')
   done.append((*k,canon(dict(lane=lane,language='en',word=w,pos=pos,classification=c,rank_changed=False,
       frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x))))
 require(len(done)==54,'reviewed lane scope count changed')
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
