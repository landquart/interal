"""Rejoin historical evidence by exact source scope, never by title similarity."""
import collections,hashlib,json,sqlite3,subprocess,sys
from pathlib import Path
src,view=sys.argv[1:]
db=sqlite3.connect(Path(src).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
q=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('prioritize.py')),src,view]))
def H(s):return hashlib.sha256(s.encode()).hexdigest()
cache={}
groups=collections.defaultdict(list);counts=collections.Counter()
safe_tables={t for t, in db.execute("select name from sqlite_master where type='table' and name like 'stage643_v%'")}
for c in q['cohorts']:
 for r in c['rows']:
  raw,=db.execute('select payload from stage643_v181_reconciled_census where id=?',(r['census_id'],)).fetchone()
  v=json.loads(raw); rs=v['all_prior_source_roles']; n=0
  for x in rs:
   assert x['table'] in safe_tables and x['scope_only']
   k=tuple(x[z] for z in ('table','model','key','sha256'))+(r['ref'],)
   if k not in cache:
    t,m,i,h,ref=k
    f,=db.execute('select payload from "'+t+'" where model=? and reference=? and reading=?',(m,ref,i)).fetchone()
    assert H(f)==h
    cache[k]=json.loads(f)
   obj=cache[k]; frozen=obj.get('frozen_readings') or []
   # Prior physical source tuple alone is not proof of the same view-level meaning.
   # The common exact key joins only when its typed locator and frozen gloss match.
   exact=[]
   for f in frozen:
    if f.get('slot')!=r['source'][2]:continue
    values=[f.get(z) for z in ('raw_glosses','glosses','native_glosses')]
    if r['gloss'] in values:exact.append(f)
   def nodes(o,depth=0):
    if not isinstance(o,dict) or depth>3:return
    yield o
    for v in o.values():
     if isinstance(v,dict):yield from nodes(v,depth+1)
   matched=[]
   for f in nodes(obj):
    s=r['source']
    slot=f.get('source_slot',f.get('slot'))
    if slot is not None and slot!=s[2]: continue
    idok=s[4] is not None and s[4] in (f.get('source_sense'),f.get('sense_id'),x['key'])
    rawok=f.get('raw_sha256')==s[3] and f.get('line',f.get('source_line'))==s[1] and slot==s[2]
    values=[f.get(z) for z in ('raw_glosses','glosses','native_glosses','dictionary_glosses','source_glosses')]
    if (idok or rawok) and r['gloss'] in values:matched.append(f)
   exact.extend(matched)
   groups[c['language'],x['table'],x['model'],x['key']].append({'census_id':r['census_id'],'source_slot':r['source_slot'],'source':r['source'],'whole_gloss_exact_subject_to_raw_fingerprint':bool(exact),'classification':x['classification'],'bound_only_or_held_not_reopened':True})
   n+=bool(exact)
  a='exact_archived_gloss_review_needed' if n else 'archived_role_not_exact_enough' if rs else 'no_archived_role_for_head'
  counts[c['language'],a]+=1
assert sum(counts.values())==sum(q['exact_unresolved_scope_counts'].values())
print(json.dumps(dict(parent_view=view,scope_counts=q['exact_unresolved_scope_counts'],route_counts={k[0]+':'+k[1]:v for k,v in counts.items()},distinct_prior_packets=len(cache),
 groups=[dict(language=l,table=t,model=m,key=k,records=v) for (l,t,m,k),v in sorted(groups.items())],
 development_triage_only=True,apply_changes=False),ensure_ascii=False,sort_keys=True,indent=2))
