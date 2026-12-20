#!/usr/bin/env python3
"""Stage7 corpus holdout; deterministic systematic quota by genre, random word positions within a separate document fold.
Subjects see only source context and the exact code-point span; model output never enters reviewer packets.
"""
import argparse,collections,hashlib,json,random
from pathlib import Path
import stage1_build as b
from draw_pilot import key as hkey

def pick():
    return "interal-en-mixed-stage7-holdout-v1-2026-12-20"
def use(i):return hkey('en-mixed-2026-holdout',i)%5==1
def choose(inp,out,units,reviewers):
    if units%50:raise ValueError('sample size must give integral quotas')
    mf=inp/'clean-manifest.json';m=json.loads(mf.read_text());ranges=collections.Counter()
    display={};lock=collections.defaultdict(list)
    for entry in m['blocks']:
        if b.strong(inp/entry['filename'])!=entry['sha256']:raise ValueError('input hash')
        for d in b.zlines(inp/entry['filename']):
            if use(d['id']):ranges[d['genre']]+=d['words']
    qs={g:units*n//50_000_000 for g,n in b.TARGET.items()}
    scans={g:iter(sorted(random.Random(hkey(pick(),g)).sample(range(ranges[g]),q))) for g,q in qs.items()}
    heads={g:next(it,None) for g,it in scans.items()};p0=collections.Counter();out.mkdir(exist_ok=True,parents=True)
    visible=[[] for _ in range(reviewers)]; ordinal=collections.Counter()
    for entry in m['blocks']:
        for d in b.zlines(inp/entry['filename']):
            i,g,n,t=d['id'],d['genre'],d['words'],d['text']
            if not use(i) or heads[g] is None:continue
            base=p0[g];nxt=base+n;p0[g]=nxt
            if heads[g]>=nxt:continue
            words=list(b.WORDS.finditer(t))
            if len(words)!=n:raise ValueError('word index mismatch')
            while heads[g] is not None and heads[g]<nxt:
                j=heads[g]-base;rr=words[j];f,e=rr.start(),rr.end()
                l=max(0,f-112);r=min(len(t),e+112)
                while l and t[l-1].isalnum():l-=1
                while r<len(t) and t[r].isalnum():r+=1
                k=ordinal[g];ordinal[g]+=1;ident=g[:3]+'-'+f'{k+1:04d}';hs=b.HASH(t[l:r].encode());
                vv={'case':ident,'genre':g,'text':t[l:r],'relative_target':[f-l,e-l],'surface':t[f:e]}
                visible[k%reviewers].append(vv)
                lock[ident]={'doc_id':i,'block':entry['block'],'raw_text_sha256':d['sha256'],'context_sha256':hs,'context_start':l,'absolute_preliminary_word':[f,e],'genre':g}
                heads[g]=next(scans[g],None)
    if dict(ordinal)!=qs or len(lock)!=units:raise ValueError('blind selection dimensions')
    rec=[]
    for j,d in enumerate(visible,1):
        p=out/f'holdout-{j}.json';b.put_json(p,d);rec.append({'name':p.name,'sha256':b.strong(p),'contexts':len(d)})
    p=out/'positions-private.json';b.put_json(p,lock)
    reg={'sample_fixed_before_grading':True,'calibration_and_training_documents_excluded_by_fold':True,'design':'unbiased word-level sampling in disjoint 20% document holdout in proportions of the eight genres, exact seeded draws; UD contraction components scored jointly/individually as defined by reviewers; do not score generalizability as if random independent annotators','source_manifest_sha256':b.strong(mf),
      'seed':pick(),'reviewer_packets':rec,'quotas':qs,'word_pool':dict(ranges),'positions_signature':b.strong(p),'reviewers_are_independent_models_not_humans':True}
    b.put_json(out/'selection-lock.json',reg);print(b.dump({'contexts':len(lock),'quotas':qs,'inputs':rec}))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage2',type=Path);a.add_argument('output',type=Path);a.add_argument('--units',type=int,default=800);a.add_argument('--reviewers',type=int,default=4);x=a.parse_args()
    choose(x.stage2,x.output,x.units,x.reviewers)
