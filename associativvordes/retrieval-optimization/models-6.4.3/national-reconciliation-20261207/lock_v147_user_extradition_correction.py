#!/usr/bin/env python3
"""Pin the exact newly authorized model distinction without touching or reassigning membership."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
EN='stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950'
RU='et11:membership:3463'
R=('stage643_model_rank','stage643_working_rank')
PRE={EN:(151,'et11:membership:3406'),RU:(159,'et11:membership:3462')}
def run(root,db,lane,out):
 en=root/'en-v147-da-user-correction/v147-da-en-owner-correction-exact.jsonl'
 ru=root/'ru-v147-da-user-correction/v146-ru-da-owner-split-3462-3463.jsonl'
 require(digest(en)=='e7fad678f736910b8e0f5f30a62b3d2327a7a7c8ca4c9d571551f91024fdee42' and
   digest(ru)=='1d8577bafcd829ec3e05b6ab08bb0700cbf2d9205999ca017943dd38ac63b38a','frozen exact DA sources changed')
 er,eb=next((x,b)for b in en.read_bytes().splitlines()if (x:=json.loads(b))['lane']==lane and x['scope']==EN)
 rr,rb=next((x,b)for b in ru.read_bytes().splitlines()if (x:=json.loads(b))['lane']==lane)
 pri=rr['current_model_preimage']; known=json.loads((root/f'active-handoff-v146/{lane}/{lane}-receipt.json').read_text())
 require(digest(db)==known['database_sha256']==er['expected_db_sha256']==pri['verified_database_sha256'],'current SQLite exact preimage drift')
 c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def scope(s):
  z,=c.execute('select m.id,m.sense_id,m.lexeme_id,m.payload,b.model_id,b.F_lower,b.F_upper,b.typed_frequency,f.word from membership m join binding b on m.id=b.membership_id join ipm_lexeme f on f.id=m.lexeme_id where m.id=?',(s,)).fetchall()
  require(not c.execute('select 1 from suspended_experimental_binding where scope=?',(s,)).fetchall(),'scope protected')
  return z
 f0=next(z['F']for z in pri['value']['documented_candidates']if z['lexeme']=='et11:lexeme:3463')
 data=[(EN,er['old_model'],er['proposed_model'],'en',er['F'],sha(eb)),(RU,rr['current_model'],rr['suggested_distinct_exact_model'],'ru',f0,sha(rb))]
 rows=[]
 for s,o,n,l,f,h in data:
  rev,peer=PRE[s];m,si,le,p,old,lo,hi,typed,w=scope(s); p0=scope(peer)
  require(old==o==p0[4] and [lo,hi]==f and er['membership_frequency_immutable'] and rr['no_new_admission_or_freq_or_rank_observation'],'active pair preimage or scope guard differs')
  a,b,raw=c.execute('select revision,child_model,payload from stage643_owner_postroot_batch_scope_route_history where scope=?',(s,)).fetchone()
  require((a,b)==(rev,old),'original active exact owner event differs')
  rank={k:sha(c.execute('select payload from '+k+' where model=?',(old,)).fetchone()[0])for k in R}
  pool={k:sha(c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(old,k)).fetchone()[0])for k in R}
  if l=='en':
   require(sha(p)==er['expected_membership_sha256'] and typed==er['expected_typed_frequency'] and
     all(er['old_model_rank_and_pool_preimages'][k]==dict(rank_sha256=rank[k],pool_sha256=pool[k])for k in R),'independent English exact mirror disagreement')
  rows.append(dict(scope=s,lexeme=le,sense=si,word=w,language=l,old_model=o,new_model=n,branch='independently lexicalized French extradition (documented ex- formative)',
   expected_F=f,expected_typed_frequency=bool(typed),expected_membership_sha256=sha(p),expected_old_rank_sha256=rank,expected_old_pool_sha256=pool,
   previous_active_route_sha256=sha(raw),proof_sha256=h,same_first_formative_documented=True,
   exact_retained_tradition_scope=peer,exact_retained_tradition_payload_sha256=sha(p0[3])))
 out.write_text(canon(sorted(rows,key=lambda a:a['language']))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 z=p.parse_args();run(z.root,z.index,z.lane,z.out)
