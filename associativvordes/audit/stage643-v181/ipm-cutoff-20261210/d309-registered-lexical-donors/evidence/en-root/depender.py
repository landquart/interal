"""Exact active documentary route for one independently published technical agent noun."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'depender-native.json').read_text())
r,=raw['records']; assert r['reference']=='depender\tnoun' and r['source'][1:3]==[85118,0]
assert (r['printed_etymology'] or '').endswith('From depend + -er (agent noun suffix).')
t='stage643_v181_reconciled_census'
u,=db.execute('select payload from '+t+' where id=?',(r['census'],)).fetchone()
v=json.loads(u); s=v['slots'][r['view_slot']]
assert v['family']=='et11:family:pend' and v['reference']==r['reference']
assert s['status']=='undecided' and not s['holds'] and s['source']==r['source'] and s['glosses']==r['gloss']
assert db.execute('select development_overlay,exact_whole_slot_model from stage643_v308_effective_scope_formation where census_id=? and source_slot=?',(r['census'],r['view_slot'])).fetchone()==(None,None)
mid='stage643:model:pend:en:prefix:away:de'
key='et11:membership:8807'
m,=db.execute('select payload from model where id=?',(mid,)).fetchone()
a,=db.execute('select payload from membership where id=?',(key,)).fetchone()
b=json.loads(a)
assert b['word']=='depend' and b['documented_model']==mid
assert db.execute('select model_id from binding where membership_id=?',(key,)).fetchone()==(mid,)
proof=dict(census_id=r['census'],census_sha256=H(u),source_slot=r['view_slot'],source_tuple=r['source'],reference=v['reference'],source_pos='noun',glosses=r['gloss'],
 active_model_anchor=dict(scope=key,model_SHA=H(m),membership_SHA=H(a),sense=b['sense'],gloss=b['gloss'],first_formative=b.get('documented_first_component')),
 exact_formation_model=mid,formation_route_status='documented_formation_admission_separate',provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,
 publisher_links=['https://www.cs.toronto.edu/km/istar/iStarShowcase_Proceedings.pdf#page=18','https://www.cin.ufpe.br/~if119/Yu-re97.pdf#page=3','https://www.merriam-webster.com/dictionary/depend'],
 analysis='Eric Yu introduced a term for the actor that depends on a second actor, Dependee, and explicitly uses depend on for that relation in the original 1997 paper. Later proceedings define the same terms. The independently attested deverbal depend + agent -er does not derive from the separate French nominal dependance. Existing depend anchor establishes the first English donor only, without identifying its exact heraldry sense or frequency with this technical noun.')
print(json.dumps(dict(formation_only_rows=[proof],untouched_prior_or_bounded=[],membership_changes=0,source_interval_changes=0,rank_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
