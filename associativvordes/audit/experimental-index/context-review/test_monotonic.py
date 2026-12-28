"""Exhaustive count-state test, including negative early exits and boundaries."""
import math,json,time
def wilson(k,n):
 z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;s=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return c-s,c+s
def decision(k,r,n,ipm,t):
 if wilson(k,n)[0]*ipm>=t:return 'pass'
 if wilson(k+n-r,n)[1]*ipm<t:return 'fail'
 return 'abstain'
states=0;counts={'pass':0,'fail':0,'abstain':0};start=time.monotonic()
for n in (1,2,3,4,8,16,32,64,96):
 for r in range(n+1):
  for k in range(r+1):
   for raw in (.1,.5,1,3,4,8,20,50,100):
    for threshold in (.5,3):
     out=decision(k,r,n,raw,threshold)
     states+=1;counts[out]+=1
     if out!='abstain':
      # Endpoints plus monotonicity of Wilson interval suffice for all possible completions.
      assert decision(k,n,n,raw,threshold)==out
      assert decision(k+n-r,n,n,raw,threshold)==out
# Verify monotonicity separately for every n<=96.
for n in range(1,97):
 pairs=[wilson(k,n) for k in range(n+1)]
 for (a,b),(c,d) in zip(pairs,pairs[1:]):assert c>=a-1e-14 and d>=b-1e-14
print(json.dumps({'count_states':states,'outcomes':counts,'synthetic':True,'seconds':time.monotonic()-start},sort_keys=True))
