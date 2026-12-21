"""French immutable MWT support, no POS or offsets rewritten."""
FORM={'au':('le','Sing'),'aux':('les','Plur')}
def check(parent, token, next_token, gap, following_source):
 if parent not in FORM:return False
 l,h,ws=token
 if h-l!=len(parent) or len(ws)!=2 or next_token is None:return False
 exp,num=FORM[parent]
 a,b=ws
 if tuple(a[:3])!=('à','à','ADP') or tuple(b[:3])!=(exp,'le','DET'):return False
 if any(k in (w[3] or '') for w in ws for k in ('Foreign=Yes','Typo=Yes','Abbr=Yes')):return False
 q,r,z=next_token
 if q<h or q-h>3 or len(z)!=1 or not gap.isspace():return False
 s,lemma,pos,feat,x,y=z[0]
 if s!=following_source or pos!='NOUN' or not s or s!=s.lower() or (x,y)!=(q,r):return False
 if ('Number='+num) not in (feat or '').split('|'):return False
 if any(k in (feat or '') for k in ('Foreign=Yes','Typo=Yes','Abbr=Yes')):return False
 return True

WRITTEN=frozenset({'discussion','encyclopedia','fiction','news','science_official'})
def admit(genre,parent,token,next_token,gap,following_source):
 """Release guard: speech stays unresolved under conflicting lemma convention."""
 return genre in WRITTEN and check(parent,token,next_token,gap,following_source)
