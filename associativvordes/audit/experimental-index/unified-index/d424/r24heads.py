from r24prep import *
import gzip,re
K=pathlib.Path('/workspace/scratch/61b362d85208/interal641/kaikki');rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"')
out={}
for l in ['de','fr','es','it','ru','en']:
 want={q for (L,i),v in R.items() if L==l for q in (v[1],v[2])};wb={x.encode() for x in want}
 for b in gzip.open(K/(l+'.gz'),'rb'):
  if not any(x in wb for x in rx.findall(b)):continue
  x=json.loads(b);w=x['word'];p=pm.get(x.get('pos')); 
  if w not in want or x.get('lang_code')!=l or not p:continue
  for s in x.get('senses',[]):
   if s.get('id') and s.get('glosses') and not s.get('form_of') and not s.get('alt_of') and not set(s.get('tags',[]))&{'obsolete','archaic','form-of','error-unrecognized-form','no-gloss','misspelling','abbreviation'}:out.setdefault(l+'|'+w+'|'+p,[]).append([s['id'],s['glosses'][-1]])
 print(l,flush=True)
json.dump(out,open('/tmp/r24-heads-private.json','w'),ensure_ascii=False)
