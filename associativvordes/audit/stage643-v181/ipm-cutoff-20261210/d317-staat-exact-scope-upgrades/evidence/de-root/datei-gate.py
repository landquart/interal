"""One exact lexical history with competing analyses at the first formative."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'datei-native.json').read_text())
r,=raw['records']; assert r['reference']=='Datei\tnoun' and r['source'][1:3]==[70832,0]
t='stage643_v181_reconciled_census'
u,=db.execute('select payload from '+t+' where id=?',(r['census'],)).fetchone()
v=json.loads(u); s=v['slots'][r['view_slot']]
assert v['family']=='et11:family:da' and v['reference']==r['reference']
assert s['status']=='undecided' and not s['holds'] and s['source']==r['source'] and s['glosses']==r['gloss']
vv='stage643_v315_effective_scope_formation'
assert db.execute('select exact_whole_slot_model from '+vv+' where census_id=? and source_slot=?',(r['census'],r['view_slot'])).fetchone()==(None,)
m='stage643:model:da:de:latin-pivot:data'
a,=db.execute('select payload from model where id=?',(m,)).fetchone()
sources=[]
for x in v['all_prior_source_roles']:
 p,=db.execute('select payload from '+x['table']+' where model=? and reference=? and reading=?',(x['model'],r['reference'],x['key'])).fetchone()
 assert H(p)==x['sha256']
 sources.append(x)
k=dict(census_id=r['census'],census_sha256=H(u),source_slot=r['view_slot'],source_tuple=r['source'],reference=v['reference'],source_pos='noun',glosses=s['glosses'],
 candidate_model=m,model_sha256=H(a),prior_archived_locks=sources,membership_not_admitted=True,provenance_exact_scope_only=True,full_scope_supported=False,rank_changes=0,
 publisher_links=['https://www.duden.de/rechtschreibung/Datei','https://link.springer.com/chapter/10.1007/978-3-662-70242-0_8','https://wissen.de/fremdwort/datei','https://wissen.de/wortherkunft/datei'],
 analysis='Duden states the analogy to Kartei; original archive-based research documents the technical conceptual transition from Kartei to Datei. The two lexicographic formulations distinguish a constrained Daten-side analogy from a blend/shortening of Daten and Kartei. Neither by itself identifies whether the overt overlapping t is demonstrably retained as the exact first formative from Daten rather than supplied by the analogy. Maintain the known lexical meaning and distinct analysis; no assignment through bare lexical similarity.')
print(json.dumps(dict(datei_gate=k,canonical_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
