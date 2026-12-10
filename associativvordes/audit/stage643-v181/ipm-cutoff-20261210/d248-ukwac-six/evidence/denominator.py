import json,sys,hashlib,collections
from pathlib import Path
src=Path(sys.argv[1]); raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
rows=[(w,int(round(v*10**6))) for one in json.loads(raw).values() for w,v in one.items()]
minimum=min(v for _,v in rows)
def convert(v,D): return (v*D+500000000000)//1000000000000
def emit(c,D): return (c*1000000000000+D//2)//D
# Require only that a cleaned token denominator cannot exceed original token count.
# Search every possible integer count underlying the smallest displayed positive IPM.
source_tokens=2128165157
candidate=[]
for c in range(1,(source_tokens*(minimum*2+1))//(2*10**12)+1):
 lo=max(1,c*10**12*2//(minimum*2+1)-1)
 hi=min(source_tokens,c*10**12*2//(minimum*2-1)+1)
 n=[D for D in range(lo,hi+1) if emit(convert(minimum,D),D)==minimum]
 for _,v in rows[:400]:
  n=[D for D in n if emit(convert(v,D),D)==v]
  if not n:break
 candidate.extend(n)
full={D:sum(emit(convert(v,D),D)==v for _,v in rows) for D in sorted(set(candidate))}
print(json.dumps({'minIPM':minimum/10**6,'all_integer_denominators_bounded_by_original_mass':source_tokens,
 'raw_count_implied_by_minimum':{D:convert(minimum,D) for D,k in full.items() if k==len(rows)},
 'candidates':[D for D,k in full.items() if k==len(rows)],'all_exact_integer_roundtrip':{D:k for D,k in full.items() if k==len(rows)},'file_rows':len(rows)}))
