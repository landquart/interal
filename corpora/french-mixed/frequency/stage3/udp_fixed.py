from bench_common import read,scores,p
from ufal.udpipe import Model,Sentence
import time,resource,json
m=Model.load(str(p/'fr_gsd.udpipe')); assert m is not None
r={}
for f in sorted((p/'gold').glob('*.conllu')):
 t=time.monotonic(); g=[]; a=[]
 for e in read(f):
  s=Sentence()
  for z in e[1]: s.addWord(z[1])
  assert m.tag(s,Model.DEFAULT)
  g.append(dict(enumerate(e[1])))
  a.append({i-1:(w.lemma,w.upostag) for i,w in enumerate(s.words) if i and i<=len(e[1]) and w.form==e[1][i-1][1]})
 r[f.stem]=dict(scores(g,a),wall_s=time.monotonic()-t)
 print(f.stem,r[f.stem],flush=True)
(p/'result-udpipe-fixed.json').write_text(json.dumps({'result':r,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
