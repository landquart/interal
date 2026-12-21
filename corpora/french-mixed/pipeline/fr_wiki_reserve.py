#!/usr/bin/env python3
"""Freeze a reproducible inter-source audit reserve before checking any matches; never treat moved draw as same holdout."""
import sqlite3,json,hashlib,collections as C,sys,re
from pathlib import Path
srcs=('vikidia','wikibooks','wikiversity','wikivoyage')
orig_counts=dict(zip(srcs,[14006,3276,2562,2198]))
def data(inpath,output,expath):
 base=Path(inpath);o=Path(output);o.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect('file:'+str(base/'catalog.sqlite')+'?mode=ro',uri=True)
 excluded={(x['source'],str(x['original_id'])) for l in open(expath) if l.strip() for x in [json.loads(l)]} if Path(expath).exists() else set()
 conflicts={(s,str(t)) for s,t in db.execute('SELECT DISTINCT d.source,d.orig FROM d JOIN (SELECT id FROM d GROUP BY id HAVING count(DISTINCT norm)>1) c ON d.id=c.id')}; hold=set()
 f=base/'candidate-holds.jsonl'
 if f.exists():hold={json.loads(l)['id'] for l in open(f) if l.strip()}
 def propose(mode):
  result=[];sums=C.Counter();rows=C.Counter();docs=set();seen=set()
  for k in srcs:
   sql='SELECT id,source,orig,words FROM d WHERE source=? ORDER BY rand,seq'
   for i,s,g,n in db.execute(sql,(k,)):
    key=(s,str(g))
    if i in seen:continue
    if mode>=1 and key in excluded:continue
    if mode>=2 and key in conflicts:continue
    if mode>=3 and i in hold:continue
    seen.add(i);result.append({'id':i,'source':s,'original_id':g});sums[s]+=n;rows[s]+=1;docs.add(key)
    if sums[k]>=2250000:break
  return result,dict(rows),dict(sums),len(docs)
 trials=[]
 for m in range(4):
  rr,nn,ss,dd=propose(m);trials.append({'mode':m,'counts':nn,'sum':sum(ss.values()),'individual_articles':dd})
  if nn==orig_counts and sum(ss.values())==9004560 and dd==19604:
   matched=True;break
 else:rr,nn,ss,dd=propose(3);matched=False
 op=o/'provisional-ids.jsonl';tmp=op.with_suffix('.tmp')
 with tmp.open('w') as f:
  for x in rr:f.write(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
 tmp.replace(op)
 m={'source_id':'French intersource lexical audit reserve','rule':'seeded rank per corpus source; 2,250,000 raw surface words each, use whole eligible fragments; exclusions before selection as stated','matches_historical_aggregate_checks_not_proof_of_byte_identity':matched,'is_newly_locked_draw':True,'original_reserve_byte_digest_not_preserved':True,'counts':nn,'words':ss,'rows':len(rr),'articles':dd,'trials':trials,'sha256':hashlib.file_digest(op.open('rb'),'sha256').hexdigest()}
 (o/'reserve-lock.json').write_text(json.dumps(m,indent=2));print(m,flush=True)
if __name__=='__main__':data(*sys.argv[1:])

