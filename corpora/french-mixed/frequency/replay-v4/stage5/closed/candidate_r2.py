"""Incremental matches only. No overrides or denominator changes."""
import gzip,json
from pathlib import Path
import closed_fr as r1
def g(w,field):
 if w:return next((x.split('=',1)[1] for x in (w[3] or '').split('|') if x.startswith(field+'=')),None)
def agreement(a,b,fields=('Gender','Number')):
 return all(g(a,k) and g(a,k)==g(b,k) for k in fields)
def normalized(w):return r1.fold(w[0]) if w else ''
ART=frozenset("le la les l' un une des ce cet cette ces mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs".split())
PRED=frozenset('dire affirmer savoir croire penser annoncer expliquer constater espérer supposer reconnaître déclarer ignorer comprendre estimer admettre apprendre rappeler assurer préciser ajouter remarquer'.split())
class Validator:
 def __init__(self,lock):
  p=Path(lock); self.base=r1.load(p); side=p.parent/'nominal-r2.tsv.gz'
  with gzip.open(side,'rt') as f:self.nom={tuple(l.rstrip('\n').split('\t')) for l in f}
 def admit(self,sen,i,j):
  if j: return None
  w=r1.at(sen,i)
  if not w:return None
  s,l,u,f,*_=w
  if u not in ('ADP','DET','AUX','PRON','SCONJ','NOUN','ADJ'):return None
  if f and any(x in f for x in ('Foreign=Yes','Typo=Yes','Abbr=Yes','VerbForm=Part','VerbForm=Ger')):return None
  if not s or s!=r1.U.normalize('NFC',s) or (s!=s.lower() and not(i==0 and s==s.capitalize())):return None
  k=(r1.fold(s),r1.fold(l),u); found=self.base.rules.get(k)
  a,b,c,d,e=(r1.at(sen,i+j) for j in (-2,-1,1,2,3))
  sb,sc,sd=(normalized(x) for x in (b,c,d))
  subj=lambda x:r1.pos(x,'PRON') and normalized(x) in r1.SUBJ
  pos=r1.pos; fin=r1.fin
  if u in ('NOUN','ADJ'):
   if k not in self.nom or not pos(b,'DET') or sb not in ART:return None
   if u=='NOUN' and s.isalpha() and agreement(w,b) and not pos(c,'PROPN'):
    return 'R2-NOUN-DIRECT-AGREEMENT'
   if u=='ADJ' and pos(c,'NOUN') and agreement(w,b) and agreement(w,c):
    return 'R2-ADJ-PRENOMINAL-AGREEMENT'
   return None
  if not found or self.base.admit(sen,i,j):return None
  if u=='ADP' and k[0] in ('à','de',"d'",'avec','dans','chez','parmi','sans','depuis','selon','contre','vers','en','pour') and pos(c,'NOUN','PROPN'):
   if pos(c,'NOUN') and not k[0] in ('en','sans','de',"d'",'avec','pour','depuis'):return None
   if pos(b,'ADP','DET') or pos(d,'PROPN'):return None
   return 'R2-ADP-BARE-NOMINAL'
  if u=='AUX' and fin(w) and (subj(b) or pos(b,'NOUN','PROPN')) and pos(c,'ADV') and normalized(c) in ('pas','plus','jamais','déjà','aussi','encore','toujours','bien','souvent'):
   if (pos(d,'VERB') and r1.feat(d,'VerbForm=Part')) or (k[1]=='être' and pos(d,'ADJ') and subj(b)):
    return 'R2-AUX-ADVERB-PREDICATE'
  if u=='DET' and k[0] in ART and pos(c,'NUM') and r1.feat(c,'NumType=Card') and pos(d,'NOUN'):
   return 'R2-DET-CARD-NOUN'
  if u=='PRON' and k[0] in r1.SUBJ and found['guard']=='PRON-SUBJECT':
   if (i==0 or pos(b,'SCONJ','CCONJ','ADV','PUNCT')) and sc in ('ne',"n'",'me',"m'",'te',"t'",'se',"s'",'nous','vous','le','la','les',"l'",'lui','leur','y','en') and fin(d) and k[0] not in ("c'",'ce'):
    return 'R2-PRON-CLITIC-FINITE'
  if u=='SCONJ' and k[0] in ("que","qu'"):
   if fin(b) and r1.fold(b[1]) in PRED and subj(c) and fin(d):
    return 'R2-QUE-SELECTING-VERB'
   if fin(b) and r1.fold(b[1]) in PRED and subj(c) and sd in ('ne',"n'",'se',"s'",'me',"m'",'te',"t'",'y','en','le','la','les',"l'",'lui','leur') and fin(e):
    return 'R2-QUE-SELECTED-CLITIC'
  return None
def load(path):return Validator(path)
