from r24prep import *
import gzip
C=collections.Counter();hits=collections.defaultdict(list);K=pathlib.Path('/workspace/scratch/61b362d85208/interal641/kaikki');c=sqlite3.connect('file:/tmp/d424-final-r24.sqlite?mode=ro',uri=True);rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"')
for l in ['de','fr','it','es','ru','en']:
 m=collections.defaultdict(list)
 for (L,i),v in R.items():
  if L!=l:continue
  n,w,p,cp,pp,g,le,ps,ad=v;k=f'GLeMM2:{l}:{n}'
  if c.execute('select status from derivative_scope_ledger_r24 where source_row_id=?',(k,)).fetchone()[0]!='needs_evidence':continue
  m[p,pp].append((i,w,ps[0][2]))
 wb={w.encode() for w,pp in m}
 for ln,b in enumerate(gzip.open(K/(l+'.gz')),1):
  if not any(v in wb for v in rx.findall(b)):continue
  x=json.loads(b);p=x['word'];pp=pm.get(x.get('pos'))
  if (p,pp) not in m or x.get('lang_code')!=l:continue
  for s in x.get('senses',[]):
   if not s.get('id') or not s.get('glosses') or s.get('form_of') or s.get('alt_of') or set(s.get('tags',[]))&{'obsolete','archaic'}:continue
   ds={u.get('word') for u in s.get('derived',[]) if isinstance(u,dict)}
   for i,w,pg in m[p,pp]:
    if w in ds:hits[l].append([i,w,p,ln,s['id'],s['glosses'][-1],pg])
 print(l,len(hits[l]),flush=True)
json.dump(hits,open('/tmp/r24-extra-hits.json','w'),ensure_ascii=False)
