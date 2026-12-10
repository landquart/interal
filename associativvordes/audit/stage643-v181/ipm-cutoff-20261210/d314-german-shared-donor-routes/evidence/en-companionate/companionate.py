"""Preserve original lexical evidence and a content-exact historical gloss boundary."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'companionate-native.json').read_text())
r,=raw['records']; assert r['reference']=='companionate\tadj' and r['source'][1:3]==[161824,0]
assert (r['printed_etymology'] or '').endswith('From companion + -ate (adjective-forming suffix).')
t='stage643_v181_reconciled_census'
u,=db.execute('select payload from '+t+' where id=?',(r['census'],)).fetchone()
v=json.loads(u); s=v['slots'][r['view_slot']]
assert v['family']=='et11:family:pan' and v['reference']==r['reference']
assert s['status']=='undecided' and not s['holds'] and s['source']==r['source'] and s['glosses']==r['gloss']
vv='stage643_v313_effective_scope_formation'
assert db.execute('select development_overlay,exact_whole_slot_model from '+vv+' where census_id=? and source_slot=?',(r['census'],r['view_slot'])).fetchone()==(None,None)
mid='stage643:model:pan:en:latin-pivot:companio'
key='et11:membership:12981'
m,=db.execute('select payload from model where id=?',(mid,)).fetchone()
a,=db.execute('select payload from membership where id=?',(key,)).fetchone()
b=json.loads(a)
assert b['word']=='companion' and b['documented_model']==mid
assert db.execute('select model_id from binding where membership_id=?',(key,)).fetchone()==(mid,)
proof=dict(census_id=r['census'],census_sha256=H(u),source_slot=r['view_slot'],source_tuple=r['source'],reference=v['reference'],source_pos='adj',glosses=s['glosses'],
 candidate_model=mid,model_payload_sha256=H(m),membership_payload_sha256=H(a),membership_not_admitted=True,provenance_exact_scope_only=True,full_scope_supported=False,rank_changes=0,
 publisher_links=['https://oregonnews.uoregon.edu/lccn/sn85042470/1927-10-21/ed-1/seq-3/','https://upload.wikimedia.org/wikipedia/commons/6/66/Journal_of_social_hygiene_%28IA_journalofsocialh11amerrich%29.pdf#page=149'],
 analysis='Knight-era original sources demonstrate intentionally non-procreative couples and easier dissolution. Lindsey’s 1927 interview does not require the pair to plan never to have children or disown all legal obligations. He describes legal marriage, limited alimony reform and mutual consent divorce while childless, and expressly says he adopted the term from prior authors. This supplies a narrower historical usage and a reason to check the original gloss, not an unrestricted new full scope or a reason to exclude other authors.')
print(json.dumps(dict(bounded_companionate=proof,canonically_applied=0),sort_keys=True,ensure_ascii=False,indent=2))
