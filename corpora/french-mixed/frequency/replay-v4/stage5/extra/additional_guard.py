"""Non-corrective French witnesses; exact context, no production or holdout references."""
import re,unicodedata as U
def fold(s):return U.normalize('NFC',s.lower().replace("’","'")) if s else ''
def at(s,i):
 if not 0<=i<len(s):return None
 a,b,ws=s[i]
 if len(ws)!=1 or ws[0][4:6]!=[a,b] or a is None or b is None:return None
 return ws[0]
def pos(w,*p):return w is not None and w[2] in p
def ft(w,f):return w is not None and f in (w[3] or '').split('|')
def fin(w):return pos(w,'VERB','AUX') and ft(w,'VerbForm=Fin')
def tag(w):return fold(w[0]) if w else ''
SUBJ={"je","j'","tu","il","elle","on","nous","vous","ils","elles"}
NEG={"pas","plus","jamais","point","rien","guère"}
def predict(seq,i):
 w=at(seq,i)
 if not w:return None
 sf=w[0]; s=fold(sf)
 if sf!=U.normalize('NFC',sf) or (sf!=sf.lower() and not(i==0 and sf==sf.capitalize())):return None
 a,b,c,d=map(lambda j:at(seq,j),(i-2,i-1,i+1,i+2)); ns=tag(c); ps=tag(b)
 if any(z in (w[3] or '') for z in ('Foreign=Yes','Typo=Yes','Abbr=Yes')):return None
 if s in ('et','mais') and c and b and pos(c,'DET','NOUN','ADJ','VERB','AUX','PRON','ADV','PROPN','ADP') and not (ps in ('mot','mots','un','le','du','les','terme','sans','des','lequel','un','unquel')):
  return (s+'-liaison',s,'CCONJ')
 if s=='et' and i==0 and pos(c,'DET','NOUN','ADV','VERB','AUX','PRON','PROPN'):return ('et-initial','et','CCONJ')
 if s=='mais' and i==0 and pos(c,'DET','NOUN','ADV','VERB','AUX','PRON','PROPN'):return ('mais-initial','mais','CCONJ')
 if s=='euh' and i!=0 and (pos(b,'VERB','PRON','NOUN','PUNCT','ADV','AUX') or pos(c,'VERB','PRON','NOUN','ADV','AUX')) and ps not in ('mot','terme','son','le','un','des','de'):
  return ('euh-filled-pause','euh','INTJ')
 if s=='à' and (pos(c,'DET','PROPN') or (pos(c,'VERB') and ft(c,'VerbForm=Inf'))) and ps not in ('lettre','mot','terme','signe','un','le','des'):
  return ('à-argument','à','ADP')
 if s=='ne' or s=="n'":
  if (fin(c) and tag(d) in NEG) or (pos(c,'PRON') and fin(d) and tag(at(seq,i+3)) in NEG):
   return ('ne-négation','ne','ADV')
 if s=='pas' and ((fin(b) and tag(a) in {'ne',"n'"}) or (fin(b) and tag(at(seq,i-3)) in {'ne',"n'"} and pos(a,'PRON'))):
  return ('pas-negated-verb','pas','ADV')
 if s in ('moi','toi','lui','elle','eux','elles','soi') and ps in ('avec','sans','chez','pour','vers','contre','sur','sous','derrière','devant','entre') and not pos(c,'VERB','AUX'):
  return ('oblique-stress-'+s,s,'PRON')
 if s in SUBJ and fin(c) and (i==0 or pos(b,'PUNCT','SCONJ','CCONJ','ADV')) and not (s in ('nous','vous') and ft(c,'Mood=Imp')):
  return ('subject-'+s, {'elle':'lui','elles':'lui','il':'lui','ils':'lui',"j'":'je'}.get(s,s),'PRON')
 if s in ('oui','ouais','non') and (i==0 or pos(b,'PUNCT')) and (i==len(seq)-1 or pos(c,'PUNCT')):
  return ('response-'+s,s,'INTJ')
 return None
class Guard:
 def __init__(self,enabled):self.enabled=set(enabled)
 def admit(self,sen,i,j):
  if j:return None
  p=predict(sen,i)
  if not p or p[0] not in self.enabled:return None
  w=at(sen,i)
  if (fold(w[1]),w[2])==p[1:]:return p[0]
def load(path):
 import json
 return Guard(json.load(open(path))['enabled'])
