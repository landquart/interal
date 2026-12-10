"""German original lookup preview for an archived reporter spelling."""
from pathlib import Path
import re,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d191-de-recorded-native'))
import compile as c
PATTERNS={'regenbogenreporter':'regenbogenreport'}
c.FLAT=PATTERNS;c.PAT=re.compile('|'.join(f'(?:{p})' for p in PATTERNS.values()))
def rejected(sub):
 c.need(c.sha(sub)==c.SUB_ORIG,'original German subtitle byte lock for overcount')
 obs={k:[] for k in PATTERNS}
 with sub.open(encoding='utf-8',errors='ignore') as f:
  for i,line in enumerate(f,1):
   w,q=line.rstrip().rsplit(maxsplit=1);w=w.lower().strip();q=int(q)
   if len(w)<=45 and w.isalpha():continue
   for k in c.keys(c.normal(w)):obs[k].append([i,w,q])
 c.need(i==1157685,'unfiltered scan length drift')
 return obs
if __name__=='__main__':
 web,sub,wheel,approved,out=map(Path,sys.argv[1:])
 y=c.scan(web,sub,wheel,approved);y['unfiltered_additional']=rejected(sub);out.write_text(c.J(y)+'\n')
 print([(k,z['upper']) for k,z in y['targets'].items()])
