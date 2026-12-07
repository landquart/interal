import sqlite3,sys,gzip,json,collections
db=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);l=sys.argv[2]
es=list(map(json.loads,gzip.open(f'../active-handoff-v128/{l}/{l}-model-split-unassigned-comparators.jsonl.gz')))
models={e['legacy_model'] for e in es}
links=collections.defaultdict(set)
for v in [123,124,125,126,127]:
 for x in map(json.loads,gzip.open(f'../active-handoff-v{v}/{l}/{l}-exact-recorded-competition.jsonl.gz')):
  if x['model'] in models:
   for p in x['proof_links']:links[p['table']].add((x['model'],x['ref'],p['reading_key']))
with open(f'{l}-raw-prior-ledgers.jsonl','w') as f:
 for t,keys in sorted(links.items()):
  co=[x[1] for x in db.execute('pragma table_info('+t+')')]
  for row in db.execute('select * from '+t+' order by '+','.join(co[:3])):
   if row[0] not in models:continue
   if co[1]=='reference':
    if tuple(row[:3]) not in keys:continue
   elif t!='stage643_v29_russian_scoped_literal_evidence':raise ValueError(co)
   f.write(json.dumps(dict(table=t,columns=co,row=row),ensure_ascii=False)+'\n')
