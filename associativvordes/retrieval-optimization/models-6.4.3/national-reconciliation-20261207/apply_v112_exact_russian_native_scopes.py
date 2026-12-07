#!/usr/bin/env python3
"""Link exact native Russian readings without identifying a coarse rank spelling."""
import argparse,gzip,hashlib,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
from verify_native_russian_exact_source_roles import load,PINS
T='stage643_v112_exact_native_russian_scopes'
BASE={'less':'95a592cb9b1587274ee1f96c3e3c16b7742e798d59c3b018b200e3e01d9b695a',
      'cond':'7df19c92afb0cad19776a95bc61a45449f301e37528d852d9bafb250b2d0826e'}
sha=lambda s:hashlib.sha256(s).hexdigest()
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)=='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72','strict original base preimage')
 p=proof/'verified-native-russian-independent-receipt.json'
 require(digest(p)=='f9ef4e198b296e72e05bb22d129817cc8e18a3f7f16a3968dd30f2d8560e2fdf','exact entire raw Russia reading preflight absent')
 receipt=json.loads(p.read_bytes())
 require(receipt['input_proof_sha256']==PINS and receipt['first_event_unproven_for_manevrenny'] and receipt['no_model_admission_rank_or_frequency_mutation'],'proof scope changed')
 pak=load(proof,'frozen-and-guard-rows.json');decision=load(proof,'ru-static-generic-native-source-handoff.json')
 a,=decision['new_evidence'];b=decision['additional_manevrennyy']
 latest=n/f'active-handoff-v111/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
 models={k for k in pak['model_guards']}
 picks={(x['model'],x['ref']):x for x in map(json.loads,gzip.open(latest,'rb'))if x['model']in models and x['kind']=='external'}
 entries={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  for x in receipt['verified_exact_source_scope']:
   w=x['word'];pos=x['pos'];r=w+'\t'+pos;key=x['exact_scope']
   if w==a['word']:
    require(x['slot']==1 and x['direct_model_status']=='same_greek_pivot_scope_documented_no_admission' and key==a['native_reading_key'],'generic native evidence cannot transfer to specialized senses')
    m=a['existing_model_candidate'];class0=a['classification'];under=a
   else:
    require(w==b['word'] and x['slot']in (0,2) and 'first_event_unproven_for_manevrenny' in receipt,'native scope mismatch')
    m=b['model_candidate'];class0='hold_exact_native_parent_scope_historical_manu_branch_not_proved';under=b
   assert m in models
   prev_word,guards=pak['model_guards'][m]
   now=picks[m,r]
   require(prev_word==w and now==guards[lane]['exact-recorded-competition'] and not any(g['reading_key']==key for g in now['proof_links']),
           'same scoped prior typed comparator not currently available')
   if w==a['word']:
    match=[g for g in now['proof_links']if g['table']=='stage643_v29_russian_scoped_literal_evidence' and g['reading_key']==a['prior_mechanics_key']]
    require(len(match)==1 and match[0]['source_proof_sha256']==(a['prior_mechanics_sha256'] if lane=='less' else 'bfa17ef8a7ba1b39b728fd26f9ce23eddcb6c60633fb15f5cec04fed36e8eee9'),'protected mechanics scope drift')
   else:
    require(len(now['proof_links'])==2 and all(g['scope_only']for g in now['proof_links']),'old exact mobility scope was lost')
   old=['external',r,now['old_F_upper'],now['current_F_upper']]
   for tab in ('stage643_model_rank','stage643_working_rank'):
    pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,tab)).fetchone()
    pool=json.loads(pp)['recorded_competitors']
    require((sha(pp.encode())==now['pool_sha256'] and pool[now['rank_ordinal']]==old)if tab=='stage643_model_rank' else pool.count(old)==1,
       'current live comparison missing in one mirror')
   entries[m,r,key]=dict(lane=lane,language='ru',word=w,pos=pos,classification=class0,rank_changed=False,
      membership_admitted=False,frequency_changed=False,other_readings_remain_open=True,
      prior_slots_retained=now['proof_links'],underlying_source=under,independent_native_exact_edition=x)
  require(len(entries)==3,'distinct exact source roles per lane required')
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in entries:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(entries.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(entries),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
