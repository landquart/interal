"""Aggregate corrected archive counters; retain POS and exact fixed-point IPM."""
import argparse, collections as C, hashlib, io, json
from pathlib import Path
import orjson as j, zstandard as z
from stage6_stats import chunks, half_even_micro_ipm, formatted_micro, checksum
def metric(a,b,k=1000):
    aa=sorted(a,key=lambda x:(-a[x],x))[:k]; bb=sorted(b,key=lambda x:(-b[x],x))[:k]
    ab=set(aa)&set(bb);union=set(aa)|set(bb)
    index1={v:i for i,v in enumerate(aa) if v in ab};index2={v:i for i,v in enumerate(bb) if v in ab}
    x=[v for v in aa if v in ab];y=[v for v in bb if v in ab]
    y={v:i for i,v in enumerate(y)};n=len(x)
    rho=None if n<2 else 1-6*sum((i-y[v])**2 for i,v in enumerate(x))/(n*(n*n-1))
    return dict(top_requested=k,overlap=len(ab),union=len(union),jaccard=(len(ab)/len(union) if union else None),spearman_among_intersection=rho)
def main():
    p=argparse.ArgumentParser();p.add_argument('stage4_manifest',type=Path);p.add_argument('--pilot',type=int);args=p.parse_args()
    base=json.loads(args.stage4_manifest.read_bytes())
    indexed=[x for x in base['archives'] if args.pilot is None or x['last']<=args.pilot]
    def path(d,a,ext):return Path(d,f"{a['first']:05}-{a['last']:05}"+ext)
    ovs=[j.loads(path('accepted-v2',a,'.json').read_bytes()) for a in indexed]
    fs=[path('counts',a,'.jsonl.zst') for a in indexed]
    by,den,status,units,last=chunks(fs,indexed,ovs)
    if args.pilot is None:assert last==12215 and units==base['annotated_words']
    approved=C.Counter();left=C.Counter();right=C.Counter()
    for (fold,l,p,cls),n in by.items():
        if cls=='observed-dictionary-head':
            approved[l]+=n;(left if fold==0 else right)[l]+=n
    assert sum(approved.values())==status['observed-dictionary-head']
    d=sum(den); out=Path('stage6-pilot' if args.pilot is not None else 'stage6');out.mkdir(exist_ok=True)
    # Private ledger; never publish unconfirmed spellings/suspect keys.
    with z.ZstdCompressor(level=7).stream_writer((out/'by_lemma_pos_fold.jsonl.zst').open('wb')) as f:
        for k,n in sorted(by.items()):f.write(j.dumps([*k,n])+b'\n')
    with (out/'accepted-headwords.tsv').open('w',encoding='utf-8',newline='\n') as f:
        f.write('lemma\tcount\tipm\n')
        for l,n in sorted(approved.items(),key=lambda x:(-x[1],x[0])):f.write(f'{l}\t{n}\t{formatted_micro(half_even_micro_ipm(n,d))}\n')
    pairs=C.Counter()
    for (fold,l,tag,cls),n in by.items():
        if cls=='observed-dictionary-head':pairs[l,tag]+=n
    assert sum(pairs.values())==sum(approved.values())
    with (out/'accepted-lemma-pos.tsv').open('w',encoding='utf-8',newline='\n') as f:
        f.write('lemma\tupos\tcount\tipm\n')
        for (l,tag),n in sorted(pairs.items(),key=lambda x:(-x[1],x[0])):f.write(f'{l}\t{tag}\t{n}\t{formatted_micro(half_even_micro_ipm(n,d))}\n')
    s=dict(stage=6,provisional=args.pilot is not None,blocks=last+1,units=units,denominator=d,
           expected_denominator_policy='UD words excluding PUNCT and SYM; no post-hoc renormalization for clean-list exclusion',
           fold_denominators=den,precision=6,rounding='decimal half-even via exact integer arithmetic',
           no_frequency_cutoff=True,rank_schema='consecutive string rank to singleton {lemma: numeric IPM}',
           dispositions=dict(status),accepted_headwords=len(approved),accepted_occurrences=sum(approved.values()),singleton_heads=sum(x==1 for x in approved.values()),
           fold_stability=[metric(left,right,k) for k in (100,1000,5000)],
           tsv_sha256=checksum(out/'accepted-headwords.tsv'),lemma_pos_tsv_sha256=checksum(out/'accepted-lemma-pos.tsv'),lemma_pos_pairs=len(pairs),count_inputs=[checksum(x) for x in fs])
    (out/'receipt.json').write_text(json.dumps(s,indent=2)+'\n')
    print(json.dumps({k:v for k,v in s.items() if k not in ('count_inputs','fold_stability')}))
if __name__=='__main__':main()
