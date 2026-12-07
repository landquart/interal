#!/usr/bin/env python3
"""Replay strictly localized English managerial and German MOTIVUS/SCHRIFT documentary roles."""
import subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v93_exact_manager_motivus_schrift_roles'
BASE={'less':'a61239b94233d82bb9d06ca9a9562de86752e77dcba7af3c625c4a255e7d91da',
      'cond':'dd10dcf68d18894858ce1406ee7d894f0a2f9021a769ef486edc8884a83b61e8'}
OLD90={'less':'76e60838897f7c56e9fe1a98b664d9b9ca82140d7b57a507439976796c8e9bed',
       'cond':'4af6a73b068e9abe9055fc39fdd9b0a324dd19275c8f49bb72ace6d46e0e01f1'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'v90-manu-positive.jsonl':('946e66eb53499c46241f37955d5e687a8a84f2e2e64cda7bc9b2f2dcd771da78',6,'en-manu-next-v92','v90'),
 'v90-manu-hold.jsonl':('1d4f8cef67311081d459384941ec27d1d21c28ae75d4e65ea91d57f696539b51',2,'en-manu-next-v92','v90'),
 'de-schrift-fresh-exact.jsonl':('cdabb40f9e2d586c6e3d01d7683835f43d2fd8e04739b126a1b13d36c93f3268',3,'de-after-staat-v92','v91'),
 'de-motivus-exact.jsonl':('f7f77c66ac63c5c36707a3ffa7564e332a56e11b654d6be7791b9da08e45bb91',4,'de-after-staat-v92','v91')}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def normalized(s):
 return ' '.join(unicodedata.normalize('NFC', unescape(s)).split()).casefold()
def text(p):
 b=p.read_bytes()
 try: s=b.decode('utf-8')
 except UnicodeDecodeError:
  require(p.name=='Motorblock.html','unexpected non-UTF8 exact source')
  s=b.decode('cp1252')
 if p.suffix!='.html':return (normalized(s),)
 return tuple(normalized(re.sub(r'<[^>]+>',j,s))for j in ('',' '))
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'immutable release source drift')
 rows=[]
 for name,(ds,num,directory,version) in PACK.items():
  p=proof/name;require(digest(p)==ds,'immutable proof packet changed')
  v=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
  require(len(v)==num,'wrong evidence packet count')
  rows.extend((x,name,directory,version)for x in v)
 def rank_rows(version):
  p=n/f'active-handoff-{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 ranks={v:rank_rows(v)for v in ('v91','v92')}
 now={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']):x for x in map(json.loads,ranks['v92'][1])}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 th=digest(typed)
 require(th=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 keys={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'])for x,_,_,_ in rows}
 typed_positions={}
 for i,b in enumerate(gzip.open(typed,'rb'),1):
  x=json.loads(b);s=x['model'],x['reference'],x['rank_ordinal']
  if x['lane']==lane and s in keys:typed_positions[s]=(i,sha(b),x['source_readings'])
 lookup={x['base_scope']['line'] for x,*_ in rows if 'base_scope' in x}
 with zipfile.ZipFile(archive) as ar:
  L={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in lookup}
 assets={}; output={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def check_sources(vals,directory):
   for q in vals:
    local=(n/directory/q['path']).resolve()
    require(local.is_relative_to(n.resolve()) and digest(local)==q['sha256'],'source exact bytes changed')
    if local not in assets:
     if local.suffix=='.pdf':
      page=q.get('physical_page',q.get('page'));require(isinstance(page,int) and page>0,'original PDF page missing')
      a0=subprocess.check_output(['pdftotext','-f',str(page),'-l',str(page),'-layout',str(local),'-']).decode('utf-8')
      assets[local]=(normalized(a0.replace('\u00ad','')),)
     else:assets[local]=text(local)
    markers=q.get('markers',[q['marker']] if 'marker' in q else []);require(markers and all(any(normalized(t) in a for a in assets[local])for t in markers),'source exact locus changed: '+str(local)+str(markers))
  for x,name,directory,version in rows:
   if directory=='en-manu-next-v92':
    m,r,k=x['model'],x['reference'],x['rank_ordinal'];word,pos=r.split('\t')
    key=x['reading_key'];a=now[m,r,k]
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'] and not any(g['reading_key']==key for g in a['proof_links']),'reviewed or unguarded English reading')
    i,rh,px=typed_positions[(m,r,k)]
    matched=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
      (x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],key,x['glosses'],x['literal_formation'])]
    require(len(matched)==1 and not matched[0]['existing_proof_links'],'exact current English physical reading changed')
    ww=x['exact_rank_witnesses'];require(len(ww)==2 and {g['rank_table']for g in ww}==MIRRORS,'two immutable typed rank mirrors missing')
    for g in ww:
     t=g['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(g['database_sha256']==OLD90[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable V90 ranking drift')
    require(len(x['active_base_memberships'])==3,'full MANU managed base set changed')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,s0,w0=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require((sha(pp.encode()),s0,w0)==(ph,si,w),'active MANU base scope changed')
    for g in x['sources']+x['shared_managerial_branch_sources']:
     check_sources([dict(path='source/'+g['extract_name'],sha256=g['extract_sha256'],markers=[g['locator']])],directory)
    c=x['classification'];require(c in {'same_first_event_exact_independent_source_reading','preserve_distinct_reading_no_transfer'},'unknown reading role')
    if not c.startswith('same'):c='hold_'+c
    require((m,r,key) not in output,'duplicate candidate reading')
    output[m,r,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=c,
       frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
    continue
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'];word,pos=r.split('\t')
   q=x['exact_recorded_source_locus'];h,lines=ranks[version];b=lines[q['line']-1];rr=json.loads(b);a=now[m,r,k]
   require(q['file_sha256']==h and q['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and all(rr[t]==a[t]for t in ('lane','model','ref','kind','rank_ordinal','pool_sha256','current_F_upper')) and
           a['kind']=='external' and a['lane']==lane and a['prior_occurrences']==rr['prior_occurrences'] and
           x['exact_recorded_pool_sha256']==a['pool_sha256'],'current exact comparator drift')
   for t in ('stage643_model_rank','stage643_working_rank'):
    p,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    stored=json.loads(p)['recorded_competitors'];v0=['external',r,a['old_F_upper'],a['current_F_upper']]
    if t=='stage643_model_rank':
     require(sha(p.encode())==a['pool_sha256'] and stored[k]==v0,'current primary exact ranking drift')
    else:
     require(stored.count(v0)==1,'current working mirror comparison missing or nonunique: '+r)
   z=x['base_scope'];bb=L[z['line']];k0=json.loads(bb)
   p,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?',(z['id'],m)).fetchone()
   require((z['id'],z['gloss'],z['gloss'])==(k0['id'],k0['gloss'],json.loads(p)['gloss']) and z.get('raw_sha256',z.get('raw_line_sha256')) in {sha(bb),sha(bb.rstrip(b'\n'))},'active exact historical model anchor changed')
   i,rh,px=typed_positions[(m,r,k)]
   if directory=='de-after-staat-v92':
    wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];sk=v['slot']
    require((i,rh,th)==(wr['line'],wr['raw_sha256'],wr['source_sha256']) and v in px and sk['slot']==0 and not v['existing_proof_links'],'German physical source position drift')
    key=x['direct_reading_key'];require(key==f"{v['source_edition']}:{v['physical_line']}:{sk['slot']}",'exact source key mismatch')
    c='documented_exact_original_native_documentary_role'
    check_sources(x['source_pin'],directory)
   require((m,r,key) not in output,'duplicate candidate reading')
   output[m,r,key]=dict(lane=lane,language=a['language'],word=word,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==15,'wrong exact reviewed scope count')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
