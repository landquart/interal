"""Classify one pinned source-only literal referral, not a canonical lexical exclusion."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'loan-source.json').read_text())
r,=raw['records']; assert r['reference']=='loan formation\tnoun' and r['source'][1:3]==[1055035,1]
assert r['printed_etymology']=='From loan + formation.'
assert r['gloss']==['Used other than figuratively or idiomatically: see loan, formation (in banking etc.)']
t='stage643_v181_reconciled_census'
u,=db.execute('select payload from '+t+' where id=?',(r['census'],)).fetchone()
v=json.loads(u); s=v['slots'][r['view_slot']]
assert v['family']=='et11:family:form' and v['reference']==r['reference']
assert s['status']=='undecided' and not s['holds'] and s['source']==r['source'] and s['glosses']==r['gloss']
vv='stage643_v309_effective_scope_formation'
assert db.execute('select development_overlay,exact_whole_slot_model from '+vv+' where census_id=? and source_slot=?',(r['census'],r['view_slot'])).fetchone()==(None,None)
assert db.execute('select exact_whole_slot_status from '+vv+' where census_id=? and source_slot=0',(r['census'],)).fetchone()==('prior_exact_scope_hold',)
proof=dict(census_id=r['census'],census_sha256=H(u),source_slot=r['view_slot'],source_tuple=r['source'],reference=v['reference'],source_pos='noun',glosses=r['gloss'],
 exact_formation_model=None,formation_route_status='documented_literal_source_cross_reference_no_independent_sense',provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,
 publisher_links=['https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz'],
 analysis='The frozen source explicitly supplies a referral to loan and formation for the literal banking use rather than a separate lexical sense. Classify just this source scope as nonindependent citation, not evidence that the full string is absent, a new formation, a new membership, or the resolution of the independently held linguistic sense at slot zero.')
print(json.dumps(dict(literal_source_cross_reference=proof,membership_changes=0,source_interval_changes=0,rank_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
