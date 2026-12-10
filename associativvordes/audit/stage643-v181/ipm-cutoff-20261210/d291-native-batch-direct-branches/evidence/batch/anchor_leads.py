"""Prioritize frozen direct-base leads; exact spelling is a retrieval key only."""
import collections,json,sqlite3,sys
from pathlib import Path
src,dum=map(Path,sys.argv[1:])
dbc=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);dbc.execute('pragma query_only=ON')
cache=json.loads(dum.read_bytes());lang=cache['language']
idx=collections.defaultdict(list)
for mid,fam,lex,ss,p,mdl in dbc.execute("SELECT m.id,m.family,l.word,m.sense_id,m.payload,b.model_id FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id WHERE m.language=? ORDER BY m.id",(lang,)):
 v=json.loads(p); g=v.get('gloss') or v.get('native_gloss')
 if isinstance(g,str) and g:
  idx[fam,lex].append(dict(parent=lex,active_model=mdl,admitted_membership=mid,admitted_exact_gloss=g[:300],sense=ss))
hits=[];ct=collections.Counter()
for row in cache['articles'].values():
 if not row['normalized_native_template_bases']:continue
 for j in row['targets']:
  x=[p for b in row['normalized_native_template_bases'] for p in idx[j['family'],b] if b!=row['word']]
  if x:
   ct['one_model' if len(set(p['active_model'] for p in x))==1 else 'ambiguous']+=1
   hits.append(dict(j,exact_same_spelling_donor_leads=x,language=lang,documented_native_formation=row['etymology'],only_leads_not_decisions=True))
print(json.dumps(dict(source_sha=cache['source_SHA'],census=ct,shortlist=hits),ensure_ascii=False,sort_keys=True,indent=2))
