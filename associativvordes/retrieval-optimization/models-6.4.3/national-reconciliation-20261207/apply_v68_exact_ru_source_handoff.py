#!/usr/bin/env python3
"""Carry exact evidence without changing eligibility, rank, corpus or protections."""
import argparse,gzip,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
from apply_v44_parent_reading_disambiguation import sha
from reconcile_national_formation import canon,digest,require
T='stage643_v68_exact_russian_source_handoff'
P='stage643_national_competitor_evidence'
MAN='stage643:model:manu:ru:latin-pivot:manuopera'
MOV='stage643:model:mov:ru:latin-pivot:mobilis'
RU='86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'
REF='манёвренный\tadj'
REF2='мебель\tnoun'
LINES={5114,352333}
D={
'manevrennyi-exact-cond-reuse.jsonl':'f5e34c2c13138934c7337b943bf517231ae115f08e897fe5d23ef9a2fdba6387',
'mebel-exact-morphology-only.jsonl':'0da5750d8a128af73c8278772089898e514e124afc886eaf1ae9eff2a60b301d',
'vasmer-indexed.txt':'549f6a89d580f0693ae023a4feca63a9e5dd36d9a0225ca843f8639d6e10c1d4',
'dwee-indexed.txt':'13f46f8b5303a9c5c589dff67e258c0f167297e8aa5de2bbc9e8cfcbfed746e1'}
def sql(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def go(root,proof,prev,main,out,lane,base,main_hash,raw):
 require(not out.exists() and digest(prev)==base and digest(main)==main_hash and digest(raw)==RU and digest(root/'et11.zip')==ARCH,'immutable release input drift')
 for k,v in D.items():require(digest(proof/k)==v,'pinned Russian evidence input changed: '+k)
 packets={}
 with gzip.open(raw,'rb') as f:
  for i,b in enumerate(f,1):
   if i in LINES:packets[i]=(b,json.loads(b))
   if len(packets)==len(LINES):break
 require(set(packets)==LINES,'exact Russian physical evidence not available')
 exports=root/'national'/'active-handoff-v65'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 refs={}
 for q in load(exports):
  if q['language']=='ru' and q['ref'] in (REF,REF2):refs[q['model'],q['ref']]=q
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for b in ar.open('database/lexemes.jsonl'):
   z=json.loads(b)
   require(z['language']!='ru' or not (set(y.casefold() for y in (z.get('lookup_forms')or[])+[z['original_spelling']])&{'манёвренный','мебель'}),
           'must not override an archival lexical identity')
 def verified_pool(db,x,m,ref):
  pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
  z=json.loads(pp);row=z['recorded_competitors'][x['rank_ordinal']]
  s=refs[m,ref]
  keep={k:y for k,y in x.items() if k not in ('handoff_artifact_sha256','full_handoff_row_sha256','exact_recorded_competitor_row','exact_recorded_competitor_row_sha256')}
  require(keep==s and s['proof_links']==[] and digest(exports)==x['handoff_artifact_sha256']
       and sha(canon(s).encode())==x['full_handoff_row_sha256'] and sha(pp.encode())==x['pool_sha256']
       and row==x['exact_recorded_competitor_row'] and sha(canon(row).encode())==x['exact_recorded_competitor_row_sha256']
       and row[:2]==['external',ref],'exact distinct source-lane rank coordinates differ')
 def active(db,m,i,s):
  j,b,=db.execute('select m.payload,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=? and m.sense_id=?',(i,s)).fetchone()
  require(b==m,'documented exact model anchor changed')
  return j
 result={}
 with sql(prev) as db,sql(main) as original:
  for n in ('манёвренный','мебель'):
   require(not db.execute("select 1 from lexical_identity where language='ru' and word=?",(n,)).fetchone(),'indexed lexical identity collision prevented')
   for p in ('residual','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_national_residual_reconciliation'):
    require(not db.execute('select 1 from '+p+' where instr(payload,?) limit 1',(n,)).fetchone(),'protected or unresolved owner candidate')
  if lane=='cond':
   names=[z[1] for z in original.execute('pragma table_info('+P+')')]
   require(len(names)==4 and names[-1]=='payload','legacy proof table layout changed')
   expr=' and '.join(c+'=?' for c in names[:3])
   for q in load(proof/'manevrennyi-exact-cond-reuse.jsonl'):
    k=q['key']; a=q['candidate_payload']; s=q['expected_less']
    key=(k['model'],k['reference'],k['sense'])
    old,=original.execute('select payload from '+P+' where '+expr,key).fetchone()
    require(MAN==key[0] and REF==key[1] and sha(old.encode())==s['payload_sha256']==a['original_less_proof_sha256']
           and json.loads(old)==s['reconstructed_canonical_payload'] and sha(canon(a).encode())==q['candidate_canonical_payload_sha256']
           and list(key)==s['key']==q['expected_cond']['key'] and not db.execute('select 1 from '+P+' where '+expr,key).fetchone(),
           'prior main exact proof differs or current proof exists')
    z0=json.loads(old)
    preserved={k:v for k,v in z0.items() if k not in ('exact_competitor_links','verified_queue_link')}
    required={k:v for k,v in a.items() if k not in ('exact_competitor_links','original_less_proof_sha256','source_proof_reused_from_verified_less_slot','verified_exact_cond_pool')}
    require(preserved==required and a['exact_competitor_links']==[dict(model=MAN,projection='cond',reference=REF)],
            'semantic or source scope changed across projections')
    j=active(db,MAN,'et11:membership:113','et11:sense:113')
    require(sha(j.encode())==q['expected_cond']['expected_base_membership_payload_sha256'] and
            json.loads(j)['documented_first_component']=='opera:lexical_compound','reused base is not the exact permitted sense')
    verified_pool(db,q['expected_cond']['rank'],MAN,REF)
    raw_b,r=packets[a['source']['line']]; aa=r['senses'][a['dictionary_sense_slot']]
    require((r['lang_code'],r['word'],r['pos'],aa['id'],aa['glosses'])==('ru','манёвренный','adj',key[2],a['dictionary_glosses'])
        and a['national_edge'] in r['etymology_text'] and a['source']['raw_sha256'] in {sha(raw_b),sha(raw_b.rstrip(b'\r\n'))}
        and not (aa.get('form_of') or aa.get('alt_of')),'same physical Russian source slot not reproduced')
    result[key]=dict(lane=lane,language='ru',word='манёвренный',pos='adj',
      classification='same_first_event_documented_exact_source_reuse_conditional',rank_changed=False,frequency_changed=False,membership_admitted=False,
      other_readings_remain_open=True,underlying_source=q)
  q,=[q for q in load(proof/'mebel-exact-morphology-only.jsonl') if q['lane']==lane]
  require(q['model']==MOV and q['reference']==REF2 and not any(q[k]for k in ('rank_changed','frequency_changed','membership_admitted','other_senses_excluded_or_decided')),
       'bibliographic contrast cannot alter membership, frequency or rank')
  verified_pool(db,q['rank'],MOV,REF2)
  d=q['physical_source']; v,r=packets[d['line']];s,=r['senses']
  require((r['lang_code'],r['word'],r['pos'],s['id'],s['glosses'])==('ru','мебель','noun',d['reading_id'],['furniture'])
       and d['raw_sha256']==sha(v.rstrip(b'\r\n')) and d['raw_sha256_with_linefeed']==sha(v) and d['source_sha256']==RU
       and not s.get('form_of') and not s.get('alt_of'),'exact physical Russian furniture reading drift')
  b=q['base_scope'];a=json.loads(active(db,MOV,b['scope'],b['sense']))
  require(a['word']=='мобильный' and a['documented_model']==MOV,'wrong underlying archival contrast')
  result[MOV,REF2,d['reading_id']]=dict(lane=lane,language='ru',word='мебель',pos='noun',
    classification='hold_historical_correspondence_and_admission_open',rank_changed=False,frequency_changed=False,membership_admitted=False,
    other_readings_remain_open=True,underlying_source=q,scope_limit='confirmed lineage, no automatic form correspondence or admission')
 require(len(result)=={'less':1,'cond':3}[lane],'incomplete exact foreign-lane source batch')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(a))for k,a in sorted(result.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(result),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','main','out','raw'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 for k in ('base-hash','main-hash'):p.add_argument('--'+k,required=True)
 a=p.parse_args();print(canon(go(a.root,a.proof,a.prev,a.main,a.out,a.lane,a.base_hash,a.main_hash,a.raw)))
