"""Conservative, non-mutating closed-class witness validator; FR closed r1."""
import json,re,unicodedata as U
def fold(s):
 return U.normalize('NFC',s.lower().replace("’","'")) if isinstance(s,str) else ''
def at(sent,i):
 if not 0<=i<len(sent):return None
 a,b,ws=sent[i]
 if len(ws)!=1:return None
 w=ws[0]
 if len(w)!=6 or w[4]!=a or w[5]!=b or not isinstance(a,int) or not isinstance(b,int) or not 0<=a<b:return None
 return w
def pos(w,*vals):return w is not None and w[2] in vals
def feat(w,v):return w is not None and v in (w[3] or '').split('|')
def fin(w):return pos(w,'VERB','AUX') and feat(w,'VerbForm=Fin')
SUBJ=frozenset("je j' tu il elle on nous vous ils elles ce c' ça".split())
MATRIX=frozenset("dire affirmer savoir croire penser annoncer expliquer constater espérer supposer reconnaître déclarer".split())
class Validator:
 def __init__(self,data):
  assert data['version']=='fr-closed-context-r1'
  self.rules={}
  for r in data['rules']:
   key=tuple(r['key'])
   if key in self.rules or not r['lexicon_rows'] or (r.get('ud_required') and not r['ud_observed']):raise ValueError('bad witness')
   self.rules[key]=r
 def admit(self,sent,ti,wi):
  if wi!=0:return None
  w=at(sent,ti)
  if not w:return None
  s,l,u,f,a,b=w
  if s!=U.normalize('NFC',s) or (s!=s.lower() and not (ti==0 and s==s.capitalize())):return None
  if f and ('Foreign=Yes' in f or 'Typo=Yes' in f or 'Abbr=Yes' in f):return None
  row=self.rules.get((fold(s),fold(l),u))
  if not row:return None
  a,b,c,d=at(sent,ti-2),at(sent,ti-1),at(sent,ti+1),at(sent,ti+2)
  sc=fold(c[0]) if c else ''; sb=fold(b[0]) if b else ''
  nominal=lambda x,y:pos(x,'NOUN') or (pos(x,'ADJ') and pos(y,'NOUN'))
  subj=lambda x:x is not None and x[2]=='PRON' and fold(x[0]) in SUBJ
  clause=subj(c) and fin(d)
  check=row['guard']
  if check=='DET-NOM': ok=nominal(c,d)
  elif check=='ADP-DET-NOM':ok=pos(c,'DET') and (pos(d,'NOUN','PROPN') or (pos(d,'ADJ') and pos(at(sent,ti+3),'NOUN')))
  elif check=='AUX-PTCP':ok=feat(w,'VerbForm=Fin') and pos(c,'VERB') and feat(c,'VerbForm=Part') and (subj(b) or pos(b,'NOUN','PROPN'))
  elif check=='AUX-ETRE-COP':ok=feat(w,'VerbForm=Fin') and ((pos(c,'VERB') and feat(c,'VerbForm=Part')) or pos(c,'ADJ')) and subj(b)
  elif check=='PRON-SUBJECT':ok=fin(c) and (ti==0 or pos(b,'SCONJ','CCONJ','PUNCT','ADV','VERB','AUX')) and (fold(s)!="c'" or fold(c[1])=='être')
  elif check=='PRON-REFLEXIVE':ok=fin(c) and subj(b)
  elif check=='CCONJ-PARALLEL':ok=(pos(b,'NOUN','ADJ','VERB','ADV','PROPN') and pos(c,b[2])) or (fin(b) and clause) or (pos(b,'PUNCT') and clause and pos(a,'NOUN','VERB','AUX','ADJ','ADV'))
  elif check=='SCONJ-CLAUSE':ok=clause
  elif check=='QUE-SELECTED-CLAUSE':ok=clause and ((fin(b) and fold(b[1]) in MATRIX) or sb=='parce')
  elif check=='INTJ-ISOLATED':ok=(ti==0 or pos(b,'PUNCT')) and (ti==len(sent)-1 or pos(c,'PUNCT'))
  elif check=='NUM-CARD-NOM':ok=feat(w,'NumType=Card') and pos(c,'NOUN') and not pos(b,'DET','NUM') and (fold(s)!='neuf' or fold(c[1]) not in {'neuf','vingt'})
  else:raise ValueError(check)
  return row['id'] if ok else None
def load(path):
 with open(path,encoding='utf-8') as f:return Validator(json.load(f))
