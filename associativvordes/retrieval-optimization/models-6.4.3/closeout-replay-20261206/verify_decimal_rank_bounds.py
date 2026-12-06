"""Recheck finite frequency and P dominance independently with decimal intervals."""
from collections import Counter,defaultdict
from decimal import Decimal as D
from pathlib import Path
import gzip,hashlib,json,sys
rank,out=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
r=json.loads((rank/'receipt.json').read_text())
for name,h in r['output_sha256'].items(): assert sha(rank/name)==h
with gzip.open(rank/'model-audit.jsonl.gz','rt') as f:
    models=list(map(json.loads,f))
pools=defaultdict(dict); min_gaps={}; counters=Counter()
def d(x):return D(str(x))
def sep(kind,gap):
    assert gap>0,(kind,gap)
    min_gaps[kind]=min(gap,min_gaps.get(kind,gap));counters[kind]+=1
for m in models:
    assert m['global_certified'] is False
    f=list(map(d,m['finite_F']));a=list(map(d,m['A']));p=list(map(d,m['finite_P']))
    assert all(abs(v-a[i]*f[i]/100)<=D('1e-12') for i,v in enumerate(p))
    assert 0<=f[0]<=f[1]<=100 and 0<=a[0]<=a[1]<=100
    for i,cap,closed in m['residual']:
        h=d(cap)
        assert closed==(h<f[0]),(m['model'],i)
        if closed:sep('admitted_strictly_dominated',f[0]-h)
        else:counters['admitted_open_or_tied']+=1
    for i,cap in m['outside_bounded']:sep('outside_strictly_dominated',f[0]-d(cap))
    for i,cap in m['outside_open']:
        assert d(cap)>=f[0]
        counters['outside_open_or_tied']+=1
    if m['finite_top_five'] is not None:pools[m['family'],m['language']][m['model']]=(p,m['finite_top_five'])
for pool in pools.values():
    for mid,(p,declared) in pool.items():
        others=[x for k,(x,z) in pool.items() if k!=mid]
        possible=sum(q[0]>p[1] for q in others)<5
        necessary=sum(q[1]>=p[0] for q in others)<5
        assert possible==declared['possible_top5'] and necessary==declared['certain_in_finite_top5']
        assert list(map(d,declared['P']))==p
        counters['finite_top_five_possible']+=possible
        counters['finite_top_five_structurally_certain']+=necessary
        counters['finite_top_five_excluded']+=not possible
assert counters['admitted_strictly_dominated']==r['counts']['bound_comparisons']
assert counters['admitted_open_or_tied']==r['counts']['open_comparisons']
assert counters['finite_top_five_excluded']==r['counts']['finite_models_excluded_from_top5']
doc={'schema':'stage643-decimal-rank-verification/1','index_sqlite_sha256':r['inputs']['index'],
    'rank_rows_sha256':r['output_sha256']['model-audit.jsonl.gz'],'rank_cells':len(pools),'checks':dict(counters),
    'minimum_positive_gaps':{k:str(v) for k,v in min_gaps.items()},'global_certified':0,
    'scope':'independent comparison of recorded numerical intervals only, not a proof of complete source or candidate horizon'}
out.write_text(json.dumps(doc,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
