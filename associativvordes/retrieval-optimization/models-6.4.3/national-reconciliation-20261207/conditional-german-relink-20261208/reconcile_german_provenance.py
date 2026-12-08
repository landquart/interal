"""Reattach already-existing German documentary proofs to exact pending source slots."""
import argparse,collections,gzip,hashlib,json,shutil,sqlite3
from pathlib import Path
from apply_exact_suffix import H,J,ro,req,sha
T='stage643_conditional_relinked_german_documents_20261208'
POLICY='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
DE='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
NATIVE='stage643_v22_native_specific_formation'
OLD={'stage643_v107_exact_date_and_verified_rejoins','stage643_v108_documentary_origin_and_crosslane_scope'}
RANK=['stage643_model_rank','stage643_working_rank']
def stable(s,f):
 return {q:s.get(q) for q in f}
def plan(base,expected_base,queue,expected_queue):
 req(sha(base)==expected_base,'wrong conditional checkpoint')
 req(sha(queue)==expected_queue,'wrong exact queue')
 pr={};hold={}
 with sqlite3.connect(ro(base),uri=True) as db,gzip.open(queue,'rt')as f:
  for x in map(json.loads,f):
   if x['language']!='de':continue
   source=x['source']; rid=H([x['language'],x['family'],x['reference'],source])
   rq=(x['reference'],x['source_kind'],x['census_key']); roles=x['prior_roles']
   if len(roles)!=1 or roles[0]['table'] not in {NATIVE,*OLD}:
    hold[rid]=dict(reference=rq[0],source=source,reason='No matching older proof for this physical edition and sense.');continue
   r=roles[0];table=r['table'];m=r['model']
   req(r['scope_only'] and source[0]==DE and rq[1]=='primary','foreign or protected scope')
   req(db.execute('select 1 from model where id=?',(m,)).fetchone(),'target model absent')
   cs=json.loads(db.execute('select payload from stage643_v163_reconciled_census where id=?',(rq[2],)).fetchone()[0])
   req(cs.get('all_prior_source_roles')==roles and (cs['family'],cs['language'],cs['reference'])==(x['family'],'de',rq[0]),'exact census drift')
   slots=[s for s in cs['slots'] if s['source']==source]
   req(slots==[x['slot']] and x['slot']['status']=='undecided' and not x['slot']['holds'],'not an untouched exact source slot')
   s=slots[0]; req(all(v in (None,m) for v in (s.get('model'),s.get('v156_structural_model'),(s.get('conditional_formation') or {}).get('model'))),'conflicting evidence')
   ev=db.execute(f'select payload from "{table}" where model=? and reference=? and reading=?',(m,rq[0],r['key'])).fetchall()
   req(len(ev)==1 and hashlib.sha256(ev[0][0].encode()).hexdigest()==r['sha256'],'older payload differs')
   z=json.loads(ev[0][0])
   req(z['lane']=='cond' and z['language']=='de' and z['membership_admitted'] is False and z['frequency_changed'] is False and z.get('rank_mutated',z.get('rank_changed')) is False,'older evidence not documentary in this lane')
   prefix=['glosses','form_of','alt_of']
   pos=rq[0].split('\t')[1]
   req(z['pos']==pos and z['word']==rq[0].split('\t')[0],'wrong exact lexical/POS scope')
   if table==NATIVE:
    req(z['frozen_source']['sha256']==source[0] and z['model']==m and z['family']==x['family'],'native provenance drift')
    old=[j for j in z['frozen_readings'] if [j['frozen_head_line'],j['slot'],j['raw_sha256']]==source[1:4]]
    req(len(old)==1 and old[0]['sense']['glosses']==s['glosses'],'no exact physical native proof')
   else:
    u=z['underlying_source']; old=u['physical_source_reading']; v=old['slot']
    req(u['model']==m and u['direct_reading_key']==':'.join(map(str,source[:3])),'cross-lane proof mismatch')
    req([old['source_edition'],old['physical_line'],v['slot'],old['raw_sha256'],v.get('id')]==source and stable(v,prefix)==stable(s,prefix),'no exact physical prior proof')
   confirmed=[]
   for rt in RANK:
    data=db.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(rt,m)).fetchone()
    req(data,'exact rank mirror absent')
    p=json.loads(data[0]);req((p['family'],p['language'])==(x['family'],'de'),'rank scope mismatch')
    rec=[q for q in p['recorded_competitors'] if q[:2]==['external',rq[0]]]
    req(len(rec)==1,'competitor absent/duplicate in live rank')
    confirmed.extend(rec)
   req(confirmed[0]==confirmed[1],'current exact rank mirrors differ')
   pr[rid]=dict(census_key=rq[2],source=source,source_kind=rq[1],language='de',family=x['family'],reference=rq[0],model=m,
     status='documented_formation_admission_separate',kind='relinked_prior_documentary_proof_not_new_evidence',
     old_documentary_record=r,original_slot_sha256=H(s),live_exact_frequency_record=confirmed[0],methodology_sha256=POLICY,
     other_source_slots_left_unchanged=len(cs['slots'])+len(cs['supplementary_slots'])-1,
     membership_admitted=False,frequency_changed=False,rank_changed=False)
 return pr,hold
def main():
 p=argparse.ArgumentParser()
 for n in ('base','queue','output','audit'):p.add_argument('--'+n,type=Path,required=n in ('base','queue'))
 for n in ('base-sha256','queue-sha256'):p.add_argument('--'+n,required=True)
 a=p.parse_args()
 ev,hold=plan(a.base,a.base_sha256,a.queue,a.queue_sha256)
 req(ev,'no exact existing proofs')
 if a.output:
  req(not a.output.exists(),'no overwrite');temp=a.output.with_suffix('.tmp');req(not temp.exists(),'stale temp')
  shutil.copyfile(a.base,temp)
  try:
   with sqlite3.connect(temp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in sorted(ev.items())])
   temp.replace(a.output)
  finally:temp.unlink(missing_ok=True)
 n=None
 if a.audit:
  import apply_exact_suffix
  apply_exact_suffix.T=T
  n=apply_exact_suffix.audit(a.base,a.audit,ev)
 print(J(dict(baseline_sha256=a.base_sha256,proofs=ev,held=hold,tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
if __name__=='__main__':main()
