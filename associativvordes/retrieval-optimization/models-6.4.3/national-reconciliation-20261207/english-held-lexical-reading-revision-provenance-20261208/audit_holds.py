"""Generate exact documentary follow-up records; never update SQLite or the queue."""
import argparse,gzip,hashlib,json
from pathlib import Path
QS='04e808c7e8bc45c80c7ec9fe5938a09e797788ce3a7bd2fc344e1d4a4383cdaa'
def audit(path,inp):
 raw=path.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=QS:raise ValueError('wrong queue baseline')
 rows=list(map(json.loads,gzip.decompress(raw).splitlines()))
 proof=json.loads(inp.read_text())
 if len(rows)!=15 or len(proof)!=5:raise ValueError('wrong audited extent')
 hits={}
 for x in rows:
  ref=x['reference']
  if ref not in proof:continue
  if ref in hits or x['language']!='en' or x['slot']['status']!='undecided':raise ValueError('exact scope drift')
  p=proof[ref]
  hits[ref]=dict(p,census_key=x['census_key'],family=x['family'],reference=ref,source=x['source'],frozen_gloss=x['slot']['glosses'],locus=f"https://en.wiktionary.org/w/index.php?oldid={int(p['revision'])}",status='open_no_independent_exact_scope_proof')
 if set(hits)!=set(proof):raise ValueError('audit scope absent')
 return dict(queue_sha256=QS,audited=len(hits),remaining=len(rows),membership_changed=False,frequency_changed=False,rank_changed=False,cases=hits)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--queue',type=Path,required=True)
 p.add_argument('--provenance',type=Path,required=True)
 a=p.parse_args()
 print(json.dumps(audit(a.queue,a.provenance),sort_keys=True,indent=2))
