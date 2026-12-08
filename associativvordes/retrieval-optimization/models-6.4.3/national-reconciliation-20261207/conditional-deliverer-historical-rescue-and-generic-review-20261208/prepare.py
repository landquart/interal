"""Bind the historical note to exact old source and membership hashes."""
import argparse,gzip,hashlib,json,sqlite3
from pathlib import Path
from apply import KEY,MEM,G,H,REF,ro,sha,req,BASE,QUEUE
old='099af8b36d494e81b8c7692af36b03757534b817a6269a240423ab5e8dcba328'
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('base','queue','earlier-queue','sources'):p.add_argument('--'+a,type=Path,required=True)
 a=p.parse_args()
 req((sha(a.base),sha(a.queue),sha(a.earlier_queue))==(BASE,QUEUE,old),'baseline drift')
 with gzip.open(a.queue,'rt')as f:x,=[z for z in map(json.loads,f) if z['census_key']==KEY]
 with gzip.open(a.earlier_queue,'rt')as f:y,=[z for z in map(json.loads,f) if z['census_key']==KEY and z['source'][2]==0]
 with sqlite3.connect(ro(a.base),uri=True)as c:
  (p,)=c.execute('select payload from membership where id=?',(MEM,)).fetchone()
  (g,)=c.execute('select payload from '+G).fetchone()
 d=dict(source=x['source'],family=x['family'],reference=x['reference'],source_slot_sha256=H(x['slot']),source_gloss=x['slot']['glosses'],membership=MEM,membership_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),generic_agent_payload_sha256=hashlib.sha256(g.encode()).hexdigest(),sources=json.loads(a.sources.read_text()),restored_generic=y)
 print(json.dumps({KEY:d},ensure_ascii=False,indent=2,sort_keys=True))
