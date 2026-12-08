import gzip,hashlib,json,sys
from pathlib import Path
from apply_exact_suffix import J,req,sha
p=Path(sys.argv[1]); proof=json.load(open(sys.argv[2]))['proofs']
expected='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
req(sha(p)==expected,'wrong German source edition')
D={a['source'][1]:a for a in proof.values()};req(len(D)==len(proof),'nonunique line')
R={}
with gzip.open(p,'rb')as f:
 for i,s in enumerate(f,1):
  if i not in D:continue
  t=D[i]; s=s.rstrip(b'\r\n')
  req(t['source'][3]==hashlib.sha256(s).hexdigest(),'physical line changed')
  a=json.loads(s)
  req(a['word']==t['reference'].split('\t')[0] and a['pos']==t['reference'].split('\t')[1],'typed source mismatch')
  l=a['senses'][t['source'][2]]
  req(l.get('id')==t['source'][4],'source sense mismatch')
  R[i]=dict(source=t['source'],reference=t['reference'],glosses=l['glosses'])
  if len(R)==len(D):break
req(len(R)==len(D),'missing source evidence')
print(J(dict(edition=expected,articles=R,verified=len(R))))
