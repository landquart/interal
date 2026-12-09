from decimal import Decimal
import sys,json
q=10**12
x=[int(v*10**6) for e in json.load(open(sys.argv[1]),parse_float=Decimal).values() for v in e.values()]
m=x[-1];m=min(x)
# A minimum approved normalized frequency corresponds to original cutoff 100.
B=200*q
lo=int(B//(2*m+1))
hi=int(B//(2*m-1))+1
def n(d,m):return (m*d+q//2)//q
def fit(d,m):return (2*n(d,m)*q+d)//(2*d)==m
c=[d for d in range(lo,hi+1) if all(fit(d,m) for m in x[:60])]
print('search',lo,hi,'candidates',c)
for d in c:
 if sum(n(d,m) for m in x)==d and all(fit(d,m) for m in x): print('exact',d,len(x))
