#!/usr/bin/env python3
"""Lock a model-blind in-domain calibration sample, separate by document from Stage7 holdout."""
import argparse,collections,heapq,json,hashlib,math,re
from pathlib import Path
import stage1_build as s

def key(prefix,ident):
 return int(hashlib.sha256((prefix+'\0'+ident).encode()).hexdigest()[:16],16)
def pilot(path,out):
    heaps=collections.defaultdict(list); lim=12
    for d in s.zlines(path):
        g=d['genre'];ident=d['id'];w=d['words']
        # Reserve a separate document hash fold for the independent Stage7 holdout.
        d0=key('en-mixed-2026-holdout',ident)
        if d0%5==1 or w<22:continue
        point=(key('en-mixed-stage3-reservoir-v1',ident)+1)/(2**64+1)
        p=math.log(point)/w
        heap=heaps[g]
        if len(heap)>=lim and p<=heap[0][0]:continue
        opts=list(s.WORDS.finditer(d['text']));t=d['text'];k=key('en-mixed-stage3-word-v1',ident)%len(opts)
        m=opts[k];offset0=m.start()
        p0=max(0,offset0-240);p1=min(len(t),m.end()+240)
        while p0>0 and t[p0-1].isalnum():p0-=1
        while p1<len(t) and t[p1].isalnum():p1+=1
        obs={'genre':g,'text':t[p0:p1],'relative_target':[m.start()-p0,m.end()-p0],'surface':m.group(),'document_sha256':d['sha256']}
        if len(heap)<lim:heapq.heappush(heap,(p,ident,obs))
        else:heapq.heapreplace(heap,(p,ident,obs))
    out.mkdir(exist_ok=True,parents=True);q=[[] for _ in range(4)];slots=[]
    for g,x in sorted(heaps.items()):
        for j,(_,ident,obs) in enumerate(sorted(x,reverse=True)):
            obs['case']=g[:3]+'-'+f'{j+1:02d}';q[j%len(q)].append(obs);slots.append({'case':obs['case'],'sha256_context':s.HASH(obs['text'].encode()),'genre':g})
    files=[]
    for i,arr in enumerate(q,1):
        p=out/f'pilot-{i}.json';s.put_json(p,arr);files.append({'file':p.name,'sha256':s.strong(p),'contexts':len(arr)})
    s.put_json(out/'lock.json',{'not_used_to_train':True,'holdout_excluded_deterministically':True,'source_sha256':s.strong(path),'selection':'genre-specific exponential PPS without replacement; uniform hashed preliminary word draw within each independently drawn document','authorities':'Private originally sampled context; human reader not assumed','files':files,'positions':slots})
    print(json.dumps({f['file']:f['contexts'] for f in files}))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('corpus',type=Path);a.add_argument('out',type=Path);x=a.parse_args();pilot(x.corpus,x.out)
