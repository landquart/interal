from tool import extrema,band,ipm
from fractions import Fraction
import random,itertools
r=random.Random(741982);counter=0
for k in range(1,13):
 for trial in range(100):
  d=[r.randrange(1,201) for _ in range(k)];c=[r.randrange(v+1) for v in d]
  groups=list(enumerate(d)); cs={i:x for i,x in enumerate(c) if x};n=sum(c);N=sum(d)
  if not n:continue
  lo,hi,h,z=extrema(n,N,cs,groups)
  f=[Fraction(n-x,N-v) for x,v in zip(c,d) if N>v]
  if not f:assert lo==hi==[];continue
  assert Fraction(*lo[:2])==min(f) and Fraction(*hi[:2])==max(f)
  assert h==(min(f)*2<=Fraction(n,N));assert z==(max(f)>=2*Fraction(n,N))
  counter+=1
assert [band(x) for x in (1,2,9,10,99,100,999,1000)]==['1','2_9','2_9','10_99','10_99','100_999','100_999','at_least_1000']
assert ipm(1,8)=='125000.000000' and ipm(1,2_000_000_000_000)=='0.000000'
print('fractional/random/integer-tie controls:',counter,'two-way omission designs passed')
