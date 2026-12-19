from stream import *
import random
rng=random.Random(13730)
candidates=[];langs=C()
for src in sources('pilot'):
 for r in read(src+'.clean.zst'):
  if r['cld'][0]=='un':
   langs[r['words']//100]+=1
   candidates.append((r['id'],r['text'][:130]))
print(len(candidates),langs.most_common(5))
for id,t in rng.sample(candidates,16):print(t.replace('\n',' '))
