import os,sys,time,json,pathlib,collections,resource
import spacy
from spacy.tokens import Doc
from bench_common import read,scores,paired,p
start=time.monotonic()
nlp=spacy.load(p/'spacy-model/fr_core_news_lg/fr_core_news_lg-3.7.0',exclude=['parser','ner','senter'])
result={'load_s':time.monotonic()-start,'spacy':spacy.__version__,'active':nlp.pipe_names,'result':{}}
for q in sorted((p/'gold').glob('*.conllu')):
 entries=read(q)
 for fixed in (True,False):
  gs=[]; vals=[]; bound=collections.Counter();t=time.monotonic(); cpu=time.process_time()
  inputs=[Doc(nlp.vocab,words=[r[1] for r in e[1]]) if fixed else e[2] for e in entries]
  for e,d in zip(entries,nlp.pipe(inputs,batch_size=32),strict=True):
   if fixed:
    gs.append(dict(enumerate(e[1])));vals.append({i:(w.lemma_,w.pos_) for i,w in enumerate(d) if i<len(e[1]) and w.text==e[1][i][1]})
   else:
    pref=[0]
    for c in e[2]:pref.append(pref[-1]+(not c.isspace()))
    bt={(pref[w.idx],pref[w.idx+len(w.text)]) for w in d if not w.is_space}
    val={(pref[w.idx],pref[w.idx+len(w.text)],0,w.text):(w.lemma_,w.pos_) for w in d if not w.is_space}
    bound.update(tp=len(e[3]&bt),gold=len(e[3]),pred=len(bt)); gs.append(e[4]);vals.append(val)
  ans=scores(gs,vals)
  if bound: ans.update(bound);ans['boundary_f1']=2*bound['tp']/(bound['gold']+bound['pred'])
  ans.update(wall_s=time.monotonic()-t,cpu_s=time.process_time()-cpu,sentences=len(entries))
  result['result'].setdefault(q.stem,{})['fixed' if fixed else 'raw']=ans
  print(q.stem,fixed,ans,flush=True)
result['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
(p/'result-spacy.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
