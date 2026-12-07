#!/usr/bin/env python3
"""Lock independently verified correct+incorrect scopes for one atomic fresh model."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b.encode()).hexdigest()
M='stage643:model:reg:en:latin-pivot:correctus'
T=('stage643_model_rank','stage643_working_rank')
IDS={'et11:membership:9945','et11:membership:9954'}
def run(root,db,lane,out):
 p=root/'v145-proof/normalized-more-packet.json'
 require(digest(p)=='dc5d418c63fec05b0aba0e8524f9f89db52c0001381c07a6a330e5aa0d5edd16','normalized documentary scope drift')
 j=json.loads(p.read_bytes())['lanes'][lane];x=[a for a in j if a['scope'] in IDS]
 hin=json.loads((root/f'active-handoff-v144/{lane}/{lane}-receipt.json').read_text())
 require(digest(db)==hin['database_sha256'] and len(x)==2 and len({a['old_model']for a in x})==2 and all(a['new_model']==M for a in x),'independent current scope and repeated exact SQLite differs')
 c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for a in x:
  s,si,le,p,m,lo,hi,typed=c.execute('select m.id,m.sense_id,m.lexeme_id,m.payload,b.model_id,b.F_lower,b.F_upper,b.typed_frequency from membership m join binding b on m.id=b.membership_id where m.id=?',(a['scope'],)).fetchone()
  require(a['sense']==si and a['lexeme']==le and a['old_model']==m and a['expected_F']==[lo,hi] and not c.execute('select 1 from suspended_experimental_binding where scope=?',(s,)).fetchall(),'fresh route preimage differs or scope protected')
  a.update(expected_membership_sha256=sha(p),expected_typed_frequency=bool(typed),same_first_formative_documented=True,
   expected_old_rank_sha256={k:sha(c.execute('select payload from '+k+' where model=?',(m,)).fetchone()[0])for k in T},
   expected_old_pool_sha256={k:sha(c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,k)).fetchone()[0])for k in T})
 out.write_text(canon(sorted(x,key=lambda a:a['scope']))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 z=p.parse_args();run(z.root,z.index,z.lane,z.out)
