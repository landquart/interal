#!/usr/bin/env python3
"""Evaluate frozen retrieval only. Working reference is not independently annotated gold."""
import collections as C, gzip, hashlib, json, pathlib as P, sqlite3, time, unicodedata as U, zipfile, statistics, math
from frequency_lookup import lookup,ro,sha,calculate
R=P.Path(__file__).parent; O=R/'final'; M=R.parent; ref=M/'Interal_reference_projection.zip'; db=O/'retrieval-final.sqlite'; freq=R/'frequency-final/frequency.sqlite'
freeze=json.loads((O/'freeze-final.json').read_text()); assert sha(db)==freeze['database_sha256']; assert sha(ref)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
assert sha(freq)==json.loads((R/'frequency-final/receipt.json').read_text())['db_sha256']
d=sqlite3.connect(ro(db),uri=True); f=sqlite3.connect(ro(freq),uri=True); sym=freeze['symmetric_mask']; queries={x[0] for x in d.execute('select id from query')}; t=time.monotonic()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def mask(q,l,w):return (d.execute('select mask from proposal where query=? and language=? and word=?',(q,l,w)).fetchone() or (0,))[0]
def counts(rows):
 return dict(total=len(rows),baseline=sum(r['baseline'] for r in rows),symmetric=sum(r['symmetric'] for r in rows),retrieved=sum(r['retrieved'] for r in rows))
def groups(rows,key):
 a=C.defaultdict(list)
 for r in rows:a[r[key]].append(r)
 return {k:counts(v) for k,v in sorted(a.items())}
report={}; allrows=[]
with zipfile.ZipFile(ref) as z, gzip.open(O/'frozen-evaluation-rows.jsonl.gz','wt',encoding='utf-8') as out:
 for split in ('development','internal_validation','archive_quarantine'):
  pre='projections/'+split+'/'; ledger=json.loads(z.read(pre+'SHA256SUMS.json'))
  for n,h in ledger.items():assert hashlib.sha256(z.read(pre+n)).hexdigest()==h,(split,n)
  def rows(n):return [json.loads(x) for x in z.read(pre+n+'.jsonl').splitlines() if x]
  family={x['id']:x for x in rows('families')};lex={x['id']:x for x in rows('lexemes')}; senses={x['id']:x for x in rows('senses')}; members=rows('effective_memberships'); models=rows('models');reps=rows('representatives'); elems=rows('elements');result=[]
  for a in members:
   x=lex[a['lexeme_id']];s=senses[a['sense_id']];assert s['lexeme_id']==x['id']; fam=a['family_id'];q=family.get(fam,{}).get('element_id');w=U.normalize('NFC',x['lemma_candidate']);l=x['language'];registered=q in queries;m=mask(q,l,w) if registered else 0
   rr=dict(split=split,id=a['id'],family=fam,query=q,registered=registered,language=l,word=w,lexeme_id=x['id'],sense_id=s['id'],model_id=a.get('model_id'),baseline=bool(m&1),symmetric=bool(m&sym),retrieved=bool(m if split=='development' else m&sym),mask=m if split=='development' else m&sym,scientific_label=a.get('scientific_label'),independent_status=a.get('independent_status'),role=a.get('role'));result.append(rr);out.write(js(rr)+'\n')
  registered=[r for r in result if r['registered']]; allrows.extend(registered if split!='archive_quarantine' else []);byid={r['id']:r for r in result}; rep_rows=[byid[x['membership_id']] for x in reps if x.get('membership_id') in byid and byid[x['membership_id']]['registered']]; model_map=C.defaultdict(list)
  for r in registered:
   if r['model_id']:model_map[r['model_id']].append(r)
  report[split]=dict(counts=counts(registered),unregistered=len(result)-len(registered),all_memberships=len(result),families=len(family),by_language=groups(registered,'language'),by_family=groups(registered,'family'),scientific_labels=dict(C.Counter(str(x['scientific_label']) for x in result)),independent_status=dict(C.Counter(str(x['independent_status']) for x in result)),normative_status=dict(C.Counter(str(x.get('normative_acceptance')) for x in elems)),archive_model_count=len(models),archive_model_status=dict(C.Counter(x['status'] for x in models)),models_with_registered_records=len(model_map),models_with_at_least_one_retrieved_record=sum(any(x['retrieved'] for x in v) for v in model_map.values()),archived_representative_retrieval=counts(rep_rows),not_membership_precision_recall=True)
  print(split,report[split]['counts'],len(result),flush=True)
assert report['development']['counts']['total']==7108 and report['internal_validation']['counts']['total']==1736
assert report['development']['counts']['baseline']==931 and report['internal_validation']['counts']['baseline']==187
assert report['development']['counts']['retrieved']==6292
assert sum(v['all_memberships'] for v in report.values())==13240
# All registered spelling profiles, not just hits. Recompute the category formula independently.
from decimal import Decimal as D, localcontext
profiles=0;lat=[];max_error=0.;missing=C.Counter()
with gzip.open(O/'registered-frequency-profiles.jsonl.gz','wt',encoding='utf-8') as out,localcontext() as ctx:
 ctx.prec=40
 for l,w in sorted({(x['language'],x['word']) for x in allrows}):
  st=time.perf_counter();r=lookup(f,l,w);lat.append((time.perf_counter()-st)*1000);sources={x['source']:x['upper_IPM'] for x in r['observations']};v=D(0)
  for cat,x in r['categories'].items():
   vals=[sources[s] for s in x['sourceIds']];weight=D(str(x['weight']));a=None if any(y is None for y in vals) else sum(D(str(y)) for y in vals)/len(vals);b=D(100) if a is None else min(D(100),(1+a).ln()/D(301).ln()*100);v+=weight*b
  max_error=max(max_error,abs(float(v)-r['F'][1]));assert r['F'][0]==0 and 0<=r['F'][1]<=100 and not r['sense_IPM_certified'];profiles+=1;missing.update(x['coverage'] for x in r['observations'] if x['upper_IPM'] is None);out.write(js(r)+'\n')
assert max_error<1e-10
# Exhaustively enumerate each query/language slot on the same frozen SQLite file.
def pct(xs):
 s=sorted(xs);return {k:round(s[math.ceil(p*len(s))-1],4) for k,p in [('p50_ms',.5),('p95_ms',.95),('p99_ms',.99)]}
slots=[];n=0;bypriority=C.Counter()
for q in sorted(queries):
 for l in ('en','de','fr','es','it','ru'):
  st=time.perf_counter();k=0
  for w,m,p in d.execute('select word,mask,search_priority from proposal_priority where query=? and language=? and (mask & ?)<>0 order by word',(q,l,sym)):k+=1;bypriority[p]+=1
  slots.append((time.perf_counter()-st)*1000);n+=k
assert n==freeze['symmetric_candidate_pairs']; assert sha(db)==freeze['database_sha256']; assert d.execute('pragma foreign_key_check').fetchall()==[]
receipt=dict(schema='stage64-frozen-evaluation/1',freeze_sha256=freeze['database_sha256'],reference_sha256=sha(ref),splits=report,benchmark=dict(slots=len(slots),enumerated_pairs=n,priority_counts=dict(bypriority),**pct(slots),scope='local full result enumeration, cached filesystem, no network'),frequency=dict(distinct_spelling_profiles=profiles,max_formula_error=max_error,unknown_source_coverage=dict(missing),**pct(lat),sense_ipm_certified=False),old_decisions=dict(d.execute('select eligibility,count(*) from catalog_decision group by eligibility')),owner_history=d.execute('select count(*) from catalog_owner_decision_history').fetchone()[0],independent_gold=False,production_changed=False,seconds=time.monotonic()-t)
(O/'evaluation.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FINISHED',js({k:v['counts'] for k,v in report.items()}),flush=True)
