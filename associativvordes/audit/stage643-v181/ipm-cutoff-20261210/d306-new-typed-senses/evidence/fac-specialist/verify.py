"""Proof state for the exact external FAC technical adjective readings; no writes."""
from pathlib import Path
import hashlib,json,sqlite3,sys
p=Path(sys.argv[1]).resolve();c=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
cid='dd27b706231354a36a3629dcfd5cce66824c0cc217951294196aa3c3405c8058'
raw,=c.execute('select payload from stage643_v181_reconciled_census where id=?',(cid,)).fetchone()
v=json.loads(raw); assert v['reference']=='effective\tadj' and v['family']=='et11:family:fac'
A={
4: dict(scope='effective divisor',kind='independent_exact_sense_documented',evidence='Debarre and Gualdi each define this exact sense by all coefficients being nonnegative, i.e. absence of negative coefficients. This verifies adjective use in this mathematical domain, not canonical donor or family membership.',links=['https://perso.imj-prg.fr/wp-content/uploads/debarre-pub/Mexico2016.pdf#page=9','https://www.math.u-bordeaux.fr/~ybilu/algant/documents/theses/gualdi.pdf#page=57']),
5: dict(scope='effective group action',kind='frozen_gloss_materially_overstates_correction_proposed',evidence='The original Penn notes require a trivial kernel: the identity acts as identity; no nonidentity element acts as the identity. The frozen gloss forbids even the identity from acting trivially. Preserve raw provenance; no exact closure pending semantic correction.',links=['https://www2.math.upenn.edu/~wziller/math661/LectureNotesLee.pdf#page=10']),
6: dict(scope='effective theory in physics',kind='published_subreading_only',evidence='Original Frankfurt course notes contrast scale-restricted effective theory with a fundamental theory. The precise frozen assertion about fundamental dynamics as they happen is broader and unsupported by this source. Preserve uncertainty over full scope.',links=['https://itp.uni-frankfurt.de/~gros/Vorlesungen/TD/1_Introduction.pdf#page=7']),
}
o=[]
for k,w in sorted(A.items()):
 s=v['slots'][k]; assert s['source'][1:3]==[44349,k] and s['status']=='undecided' and not s['holds']
 o.append(dict(w,census_id=cid,index=k,exact_raw_source=s['source'],raw_frozen_gloss=s['glosses']))
assert not c.execute("select 1 from model where language='en' and family=? and lower(id) like '%effectivus%'",(v['family'],)).fetchone()
print(json.dumps(dict(reference=v['reference'],census_sha256=hashlib.sha256(raw.encode()).hexdigest(),notes=o,scope_overlays=[],registry_changes=0,admission_changes=0,source_interval_changes=0,rank_changes=0,production_changed=False),sort_keys=True,ensure_ascii=False,indent=2))
