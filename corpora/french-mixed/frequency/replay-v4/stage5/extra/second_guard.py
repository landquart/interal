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
 if s=='et' and (c or b) and ps not in ('mot','mots','un','le','du','les','terme','sans','des','lequel') and ns not in (':',):
  return ('et-extended','et','CCONJ')
 if s=='mais' and (c or b) and ps not in ('mot','mots','un','le','du','les','terme','sans','des','lequel'):
  return ('mais-extended','mais','CCONJ')
 if s in ('le','la','les') and (pos(c,'NOUN','PROPN','NUM') or (pos(c,'ADV','ADJ') and pos(d,'NOUN','PROPN'))):
  return ('definite-nominal','le','DET')
 if s in ('est','sont','était','étaient','suis','es','sommes','êtes','étions','étais','étiez','sera','serait','sera','seront','seraient','soit','soient','être'):
  cop_verb=pos(c,'VERB') and ft(c,'VerbForm=Part')
  adjacent_pron=ps in {"c'","ce","ça","il","elle","ils","elles","on","nous","vous","je","tu"}
  predicate=pos(c,'ADJ','DET','NOUN','PROPN','PRON','ADP','ADV') and not fin(c)
  if cop_verb or (adjacent_pron and predicate) or (s in ('est','sont','était','étaient') and pos(b,'NOUN','PROPN') and pos(c,'ADJ')):
   return ('être-predicate','être','AUX')
 if s in ('a','ont','avait','avaient','ai','as','avons','avez','aurait','aura','avoir','ayant') and pos(c,'VERB') and ft(c,'VerbForm=Part'):
  return ('avoir-composé','avoir','AUX')
 if s in ('que',"qu'") and ps=='parce' and c:return ('parce-que','que','SCONJ')
 if s in ('que',"qu'") and ps in ('puis','afin','tandis','alors','pendant','avant','après') and c:
  return ('que-locution-'+ps,'que','SCONJ')
 if s in ('de',"d'") and ((tag(a),ps) in {('à','cause'),('à','côté'),('à','partir'),('à','propos'),('à','force'),('en','raison'),('en','face'),('en','dehors'),('loin','loin')} or ps in ('près','auprès','autour','hors','afin','loin')):
  return ('de-governor','de','ADP')
 if s in ('il','elle','ils','elles',"j'",'je','tu','nous','vous','on'):
  ff=fin(c) or (pos(c,'PRON','ADV') and fin(d))
  if ff and (i==0 or pos(b,'PUNCT','SCONJ','CCONJ','ADV')) and not (s in ('nous','vous') and (ft(c,'Mood=Imp') or ft(d,'Mood=Imp'))):
   return ('subject-'+s, {'elle':'lui','elles':'lui','il':'lui','ils':'lui',"j'":'moi','je':'moi','tu':'toi'}.get(s,s),'PRON')
 if s=='pas' and ((fin(b) and tag(a) in {'ne',"n'"}) or (fin(b) and tag(at(seq,i-3)) in {'ne',"n'"} and pos(a,'PRON'))):
  return ('pas-negated-verb','pas','ADV')
 if s=='euh' and ps not in ('mot','terme','son','le','un','des','de'):
  return ('euh-filled-pause','euh','INTJ')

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
