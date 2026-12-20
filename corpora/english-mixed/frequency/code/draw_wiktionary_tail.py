#!/usr/bin/env python3
"""Build a narrow public-title lexical review queue from actually observed, still-unconfirmed ordinary word keys.
Prioritisation only: never a corpus frequency cutoff and never sends index or contextual content.
"""
import argparse,collections,io,json,re
from pathlib import Path
import zstandard as zstd
def input_counts(indir):
    overall=collections.Counter();sites=collections.defaultdict(set)
    for p in sorted(indir.glob('counts-*.jsonl.zst')):
        with zstd.open(p,'rt',encoding='utf-8') as f:
            for r in f:
                src,g,fold,l,pos,cl,n=json.loads(r)
                if cl!='unconfirmed_head_or_pos' or pos not in ('NOUN','ADJ','VERB','ADV','INTJ') or not (re.fullmatch(r'[a-z]{3,30}(?:-[a-z]{2,20}){0,2}',l)):
                    continue
                overall[l,pos]+=n;sites[l,pos].add(src)
    return overall,sites
def run(indir,output,maximum,meta):
    c,s=input_counts(indir);req=set();r=[]
    for k in sorted(c,key=lambda z:(-len(s[z]),-c[z],z[0],z[1])):
        l,p=k
        # Multiple public publication sources are required before sending a query; unknown identifiers with one origin stay private.
        if len(s[k])<2 or (len(req)>=maximum and l not in req):continue
        req.add(l);r.append((l,p))
    output.write_text(''.join(f'{l}\t{p}\n' for l,p in r))
    info={'confirmed_stage5_blocks_read':len(list(indir.glob('counts-*.jsonl.zst'))),'unconfirmed_candidate_pairs_reviewed_for_safety':len(c),'distinct_public_dictionary_queries':len(req),'headword_pos_queries':len(r),
          'policy':'Scope to ordinary alphabetical/headword candidates observed across two independent public source labels; exact homogeneous evidence only. This extra lookup queue is not an output frequency threshold.'}
    meta.write_text(json.dumps(info,indent=2,sort_keys=True)+'\n');print(info)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('counts',type=Path);a.add_argument('requests',type=Path);a.add_argument('stats',type=Path);a.add_argument('--max-titles',type=int,default=380);x=a.parse_args();run(x.counts,x.requests,x.max_titles,x.stats)
