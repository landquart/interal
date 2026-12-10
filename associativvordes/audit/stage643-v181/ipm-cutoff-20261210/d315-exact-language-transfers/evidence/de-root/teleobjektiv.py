"""Pin exact optical scope of Teleobjektiv to evidence; preserve the absent registry key."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'teleobjektiv-native.json').read_text())
r,=raw['records']; assert r['reference']=='Teleobjektiv\tnoun' and r['source'][1:3]==[31969,0]
t='stage643_v181_reconciled_census'
u,=db.execute('select payload from '+t+' where id=?',(r['census'],)).fetchone()
v=json.loads(u); s=v['slots'][r['view_slot']]
assert v['family']=='et11:family:jac' and v['reference']==r['reference']
assert s['status']=='undecided' and not s['holds'] and s['source']==r['source'] and s['glosses']==r['gloss']
vv='stage643_v314_effective_scope_formation'
assert db.execute('select development_overlay,exact_whole_slot_model from '+vv+' where census_id=? and source_slot=?',(r['census'],r['view_slot'])).fetchone()==(None,None)
model_sha={i:H(p) for i,p in db.execute("SELECT id,payload FROM model WHERE family='et11:family:jac' AND language='de' ORDER BY id")}
assert not any('objectiv' in i or 'obiectiv' in i for i in model_sha)
mo,=db.execute("select payload from membership where id='et11:membership:5603'").fetchone()
m=json.loads(mo)
assert m['word']=='objektiv' and m['documented_model']=='stage643:model:jac:de:prefix:toward:ob'
print(json.dumps(dict(census_id=r['census'],census_sha256=H(u),source_slot=r['view_slot'],source_tuple=r['source'],reference=v['reference'],source_pos='noun',glosses=s['glosses'],
 candidate_model=None,known_models=model_sha,contrast_scope=m['scope'],contrast_scope_sha256=H(mo),membership_not_admitted=True,provenance_exact_scope_only=True,rank_changes=0,
 publisher_links=['https://www.duden.de/rechtschreibung/Teleobjektiv','https://www.duden.de/rechtschreibung/Objektiv','https://lautwandel.de/lemma/objektiv/pfeifer_etym'],
 analysis='Duden states Teleobjektiv from tele- plus the noun Objektiv. Pfeifer gives the exact optical noun as the nineteenth-century shortening of Objektivglas, with the older independent adjectival objectivus branch and parallel French objectif. There is no confirmed active German exact model for this optical first -iv carrier. The generally objective/neutral active adjective cannot prove or replace the distinct exact optical history. This verifies a narrow formation proposal and prevents bare-ob substitution, not an automatic model addition.'),sort_keys=True,ensure_ascii=False,indent=2))
