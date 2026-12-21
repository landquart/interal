"""Independent numeric check: SQL regroup & Python Fractions, not production counters or rounding."""
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import csv,gzip,hashlib,heapq,json,sqlite3,sys,unicodedata
NORM=lambda s:unicodedata.normalize('NFC',s).casefold().replace('’',"'").replace('‑','-').replace('‐','-')
def band(n):return 0 if n==1 else 1 if n<=9 else 2 if n<=99 else 3 if n<=999 else 4
def rounded(num,den):
 val=Fraction(num*1000000000000,den);half_even=round(val)
 return '%d.%06d'%(half_even//1000000,half_even%1000000)
def records(p):
 with gzip.open(p,'rt',encoding='utf-8',newline='') as f:yield from csv.DictReader(f,delimiter='\t')
def verify(database,directory):
 D=Path(directory);a=json.loads((D/'summary.json').read_text())
 cx=sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True);cx.execute('pragma query_only=ON');cx.execute('begin')
 N=cx.execute('select sum(N) from block').fetchone()[0];assert N==a['N'] # input may not advance in real time, snapshot/complete replica required
 sels=[[] for _ in range(5)]
 for r in records(D/'leave_one_out.private.tsv.gz'):
  n=int(r['confirmed_n']);h=int(hashlib.sha256((r['lemma']+'\t'+r['UPOS']).encode()).hexdigest(),16)
  sel=sels[band(n)];heapq.heappush(sel,(-h,r['lemma'],r['UPOS'],n))
  if len(sel)>12:heapq.heappop(sel)
 ranked={(l,p) for group in sels for _,l,p,n in group}
 wanted={r['projected_D415_surface'] for r in records(D/'D415_all_memberships.private.tsv.gz')}
 assert len(wanted)==1302
 sg={'genre':defaultdict(Counter),'src':defaultdict(Counter)};total=Counter();matched=defaultdict(Counter);hyp=defaultdict(Counter)
 for l,p,s,g,n in cx.execute('select lemma,pos,src,genre,n from counts'):
  if (l,p) in ranked:
   sg['genre'][(l,p)][g]+=n;sg['src'][(l,p)][s]+=n;total[l,p]+=n
  if NORM(l) in wanted:matched[NORM(l)][p]+=n
 for l,p,n in cx.execute('select lemma,pos,sum(n) from uncertain group by lemma,pos'):
  if NORM(l) in wanted:hyp[NORM(l)][p]+=n
 ds={col:dict(cx.execute('select '+col+',sum(N) from denominator group by '+col)) for col in ('src','genre')}
 for r in records(D/'leave_one_out.private.tsv.gz'):
  k=r['lemma'],r['UPOS']
  if k not in ranked:continue
  n=total[k];assert int(r['confirmed_n'])==n and int(r['global_N'])==N and r['global_lower_IPM']==rounded(n,N)
  for col,label in [('src','source'),('genre','genre')]:
   v={z:Fraction(n-sg[col][k][z],N-h) for z,h in ds[col].items() if 0<h<N}
   low,high=r['omit_'+label+'_for_minimum'],r['omit_'+label+'_for_maximum']
   if not v:assert not low and not high;continue
   assert v[low]==min(v.values()) and v[high]==max(v.values())
   assert r['minimum_'+label+'_LOO_IPM']==rounded(v[low].numerator,v[low].denominator)
   assert r['maximum_'+label+'_LOO_IPM']==rounded(v[high].numerator,v[high].denominator)
 seen=set()
 for r in records(D/'D415_all_memberships.private.tsv.gz'):
  mid,s,p=r['membership_id'],r['projected_D415_surface'],r['UPOS_exact_match'];assert mid not in seen;seen.add(mid)
  assert int(r['confirmed_same_lemma_UPOS_lower_count'])==matched[s][p]
  assert int(r['unverified_same_candidate_UPOS'])==hyp[s][p]
  assert int(r['confirmed_other_UPOS'])==sum(matched[s].values())-matched[s][p]
  assert int(r['unverified_other_UPOS'])==sum(hyp[s].values())-hyp[s][p]
  assert r['IPM_lower_bound_if_positive']==(rounded(matched[s][p],N) if matched[s][p] else '')
 assert len(seen)==1364
 cx.rollback();cx.close()
 return {'independent_fractional_extrema_checked':len(ranked),'eligible_groups':{k:len(v) for k,v in ds.items()},'D415_membership_rows_checked':len(seen),'eligible_N':N}
if __name__=='__main__':print(json.dumps(verify(*sys.argv[1:]),sort_keys=True))
