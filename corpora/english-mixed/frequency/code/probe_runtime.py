#!/usr/bin/env python3
"""Real shard throughput / RSS probe; no reuse of results or tuning on the holdout."""
import argparse,concurrent.futures,collections,resource,time
from pathlib import Path
import annotate_stage4 as a
import stage1_build as b
def preview(inp):
    docs=[];c=collections.Counter()
    for block in b.zlines(inp):
        if c[block['genre']]>=4500 or len(block['text'])>11000:continue
        from hashlib import sha256
        if int(sha256(('speed-probe-v1'+block['id']).encode()).hexdigest()[:8],16)%5>0:continue
        d=block.copy();docs.append(d);c[d['genre']]+=d['words']
        if len(c)==8 and all(v>=4500 for v in c.values()):break
    return docs
def seq(task):
    return sum(len(x) for r in a.generated(task) for x in r['sentences'])
def run(src,mods,engine,workers):
    docs=preview(src);a.init(engine,mods); seq(docs[:3])
    start=time.monotonic()
    tk=seq(docs)
    elapsed=time.monotonic()-start
    return {'engine':engine,'workers':1,'fixed_probe_unique_docs':len(docs),'preliminary_words':sum(x['words'] for x in docs),'ud_tokens':tk,'wall_seconds':elapsed,'tokens_per_second':tk/elapsed,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('corpus',type=Path);p.add_argument('models',type=Path);p.add_argument('output',type=Path);p.add_argument('--engine',required=True);z=p.parse_args()
    o=run(z.corpus,z.models,z.engine,1);b.put_json(z.output,o);print(b.dump(o),flush=True)
