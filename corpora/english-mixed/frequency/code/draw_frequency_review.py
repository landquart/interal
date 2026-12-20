#!/usr/bin/env python3
"""Stage7 supplemental human/model review packets for high-, mid-frequency and rare headwords.
Uses observed contexts, source-provided offsets, no usage manufactured. Not a blind estimator of population-wide accuracy."""
import argparse,collections,concurrent.futures,csv,hashlib,heapq,json,multiprocessing as mp
from pathlib import Path
import stage1_build as base
import audit_stage5_final as ev
import english_context_patches as en
from draw_holdout import use as reserved_holdout

def wanted(path):
    head=[]
    with path.open() as f:
        for i,d in enumerate(csv.DictReader(f,delimiter='\t'),1):
            head.append((d['lemma'],int(d['count']),d['dominant_upos'].split('|'),i))
    ranks={
      'high':[(l,n,pp) for l,n,pp,i in head if i<=160],
      'medium':[(l,n,pp) for l,n,pp,i in head if 1200<=i<=6800 and n>=5],
      'rare_single':[(l,n,pp) for l,n,pp,i in head if n==1],
      'rare_few':[(l,n,pp) for l,n,pp,i in head if 2<=n<=4]}
    q={}
    for k,rows in ranks.items():
        limit=24
        ranked=sorted(rows,key=lambda a:hashlib.sha256(('en-s7-head-audit-v1:'+k+':'+a[0]).encode()).hexdigest())
        if len(ranked)<limit:raise ValueError('not enough eligible heads in '+k)
        for l,n,ps in ranked[:limit]:q[l]=(k,n,ps)
    return q
def look(z):
    src,ann,patch,blk,w=z
    a=ann/f'annotations-{blk["block"]:04d}.jsonl.zst';p=patch/f'patches-{blk["block"]:04d}.jsonl.zst'
    r=collections.defaultdict(list);hits={}
    for q in base.zlines(p):
        r[q['doc_id'],q['sentence_id']].append(q)
    for d,clean in zip(base.zlines(a),base.zlines(src/blk['filename']),strict=True):
        if d['id']!=clean['id'] or d['sha256']!=clean['sha256']:raise ValueError('wrong source row')
        t=clean['text'];i=d['id'];
        # Keep distinct from the main 800. Source-derived rarity strips all predictor information from human/model packets.
        if reserved_holdout(i):continue
        for seq,toks in enumerate(d['sentences'],1):
            row=en.apply_exact_patches(toks,r.get((i,seq),[]),doc_id=i,sentence_id=seq)
            for x in row:
                l=ev.key(x[1])
                if l not in w or x[2] not in w[l][2]:continue
                k=hashlib.sha256(('en-s7-head-spot-dev:'+l+':'+i+':'+str(x[6])).encode()).hexdigest()
                prev=hits.get(l)
                if prev is None or k<prev[0]:
                    a,z=x[6],x[7];p0=max(0,a-120);p1=min(len(t),z+120)
                    while p0 and t[p0-1].isalnum():p0-=1
                    while p1<len(t) and t[p1].isalnum():p1+=1
                    if a>=z or z>len(t):raise ValueError('invalid true context span')
                    hits[l]=(k,{'text':t[p0:p1],'relative_target':[a-p0,z-p0],'genre':d['genre'] ,'surface':t[a:z]},(d['id'],a,z,x[1],x[2]))
    return hits
def main():
 a=argparse.ArgumentParser()
 for n in ('stage2','stage4','stage5','stage6','out'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--workers',type=int,default=3);q=a.parse_args()
 w=wanted(q.stage6/'accepted-headwords.tsv');m=json.loads((q.stage2/'clean-manifest.json').read_text());ts=[]
 for z in m['blocks']:ts.append((q.stage2,q.stage4,q.stage5,z,w))
 hits={}
 with concurrent.futures.ProcessPoolExecutor(q.workers,mp_context=mp.get_context('fork')) as pp:
    for r in pp.map(look,ts,chunksize=1):
        for l,z in r.items():
            if l not in hits or z[0]<hits[l][0]:hits[l]=z
 q.out.mkdir(exist_ok=True,parents=True);out=[[],[],[]];hidden={};stats=collections.Counter()
 for c,(l,(_,r,h)) in enumerate(sorted(hits.items()),1):
    case='freq-spot-%03d'%c;grp,n,p=w[l];hidden[case]={'stratum':grp,'lemma_count':n,'opaque_ref':h};stats[grp]+=1
    out[(c-1)%len(out)].append(dict(case=case,**r))
 rec=[]
 for i,rr in enumerate(out,1):
    p=q.out/f'frequency-spot-{i}.json';base.put_json(p,rr);rec.append([i,base.strong(p),len(rr)])
 base.put_json(q.out/'private-locator.json',hidden)
 base.put_json(q.out/'selection-receipt.json',{'subsample':'after-build frequency-stratified review separate from unsighted 800; no cutoffs in corpus list','headwords_selected':len(w),'real_contexts_materialized':len(hits),'no_heldout_case_mixed':True,'missing_contexts_because_confined_to_reserved_holdout_or_POS_scope':len(w)-len(hits),'by_coverage_group':stats,'packets':rec})
if __name__=='__main__':main()
