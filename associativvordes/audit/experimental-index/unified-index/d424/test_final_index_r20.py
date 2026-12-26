"""python test_final_index_r20.py d424-index.sqlite [local-pilot-first.sqlite local-pilot-replay.sqlite]"""
from pathlib import Path
import sqlite3,sys
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
d=ro(sys.argv[1]);assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
assert dict(d.execute('select disposition,count(*) from final_key_ledger group by 1'))==dict(supported=141,incompatible_in_scoped_evidence=873,frequency_not_demonstrated=143,semantics_or_form_not_demonstrated=30,missing_required_data=13)
assert d.execute('select count(*) from reading_status').fetchone()==(139,) and d.execute('select count(*) from scoped_primary_chain').fetchone()==(24,)
assert d.execute('select count(*) from reviewed_derivative_route').fetchone()==(8188,) and d.execute('select sum(N) from v5_evidence_shard').fetchone()==(10078319,)
assert set(i for i, in d.execute("select candidate_id from source_scope_review_r20 where review_disposition='previous_exclusion_not_demonstrated'"))=={10,12,18,785}
for i in (153,278,887):
 assert d.execute("select existing_d423_routes from source_scope_review_r20 where candidate_id=?",(i,)).fetchone()[0]!='[]'
 assert d.execute('select id from reading_status where id=?',(i,)).fetchone() is None
assert d.execute("select sum(semantic_memberships_added) from anchored_sense_audit_r20").fetchone()==(0,)
assert d.execute('select count(*) from sense_guard_r20').fetchone()==(1,) and d.execute('select count(*) from donor_witness_guard').fetchone()==(3,)
if len(sys.argv)==4:
 a,b=map(ro,sys.argv[2:]);assert list(a.execute('select * from link order by rowid'))==list(b.execute('select * from link order by rowid'))
print('OK: exactly four reasoned downgrades, no false new positives, protected routes unchanged, optional reruns identical.')
