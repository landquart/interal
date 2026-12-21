import json
from collections import Counter,defaultdict
from pathlib import Path
def rows(p):
 for l in p.open(): yield json.loads(l)
r=defaultdict(Counter)
skip={'PUNCT','SYM'}
for q,a,b in zip(rows(Path('dev.jsonl')),rows(Path('dev-fast.private.jsonl')),rows(Path('dev-char.private.jsonl')),strict=True):
 assert q['id']==a['id']==b['id']
 assert a['text_sha256']==b['text_sha256']
 x={tuple(t[:3]):t for t in a['tokens']}; y={tuple(t[:3]):t for t in b['tokens']}
 s=r[q['genre']]
 s.update(contexts=1,boundary_mismatch=len(x.keys()^y.keys()))
 for k in x.keys()&y.keys():
  u,v=x[k],y[k]
  if u[6] in skip and v[6] in skip: continue
  s.update(positions=1,lemma_disagree=int(u[5]!=v[5]),pos_disagree=int(u[6]!=v[6]),joint_disagree=int(u[5:7]!=v[5:7]))
d={'by_genre':r,'total':sum(r.values(),Counter()),'interpretation':'paired disagreement, no human gold, separate dev only'}
Path('dev-aggregate.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
print(json.dumps(d,indent=2))
