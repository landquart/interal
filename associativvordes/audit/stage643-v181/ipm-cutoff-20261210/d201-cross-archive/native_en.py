"""Rescan only source files, in parallel, for remaining archived competitor heads."""
from pathlib import Path
import re,sys
from concurrent.futures import ProcessPoolExecutor
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d196-en-native-bulk'))
import source as s
PATTERNS={
 'contributorily':'contributoril',
 'noncontributory':'noncontributor(?:y|i)',
 'consequentness':'consequentnes',
 'assigner':'assigner','misassignment':'misassignmen','self-contradiction':'selfcontradict','self-contradictory':'selfcontradict'
}
s.FLAT=PATTERNS;s.REG={k:re.compile(v) for k,v in PATTERNS.items()};s.PAT=re.compile('|'.join(f'(?:{p})' for p in PATTERNS.values()))
assert all(k in s.keys(s.normal(k)) for k in PATTERNS)
def rejected(path,y):
 h,orig,den,lines,uniq,out_hash=s.SUB[y]
 s.need(s.sha(path)==orig,'original subtitle exact byte lock for overcount')
 obs={k:[] for k in PATTERNS}
 with path.open(encoding='utf-8',errors='ignore') as f:
  for i,line in enumerate(f,1):
   w,q=line.rstrip().rsplit(maxsplit=1);w=w.lower().strip();q=int(q)
   if len(w)<=45 and w.isalpha():continue
   for k in s.keys(s.normal(w)):obs[k].append([i,w,q])
 s.need(i==lines,'unfiltered scan length drift')
 return obs
if __name__=='__main__':
 web,r16,r18,wheel,approved,out=map(Path,sys.argv[1:])
 with ProcessPoolExecutor(3) as e:
  tasks=[e.submit(s.web_replay,web,approved),e.submit(s.subtitle_replay,2016,r16,wheel,approved),e.submit(s.subtitle_replay,2018,r18,wheel,approved)]
  rows=[f.result() for f in tasks]
  extras=[e.submit(rejected,path,y) for y,path in ((2016,r16),(2018,r18))]
  for row,f in zip(rows[1:],extras,strict=True):row['unfiltered_additional']=f.result()
 out.write_text(s.J(rows)+'\n')
 print([(x['source'],x['rows'],sum(map(len,x['observations'].values()))) for x in rows])
