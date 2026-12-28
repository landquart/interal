"""Partial review of a fixed random sample; only human-confirmed labels count.
Wilson nominal interval is inherited from project methodology. The bounds here
are conservative relative to reviewing all n contexts. Unknown, ambiguous,
unreviewed or merely predicted machine labels never count as a certainty.
"""
import math
def wilson(k,n,z=1.96):
 if not 0<=k<=n or n<1:raise ValueError((k,n))
 p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d
 h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return max(0,c-h),min(1,c+h)
def interval(positive,negative,n,raw_ipm):
 if min(positive,negative,raw_ipm)<0 or positive+negative>n or n<1:raise ValueError((positive,negative,n,raw_ipm))
 return wilson(positive,n)[0]*raw_ipm,wilson(n-negative,n)[1]*raw_ipm
def outcome(positive,negative,n,raw_ipm,threshold):
 lo,hi=interval(positive,negative,n,raw_ipm)
 if lo>=threshold:return 'pass'
 if hi<threshold:return 'fail'
 return 'abstain'
