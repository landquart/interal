"""Small non-mutating rejection cases against exact D211 rank evidence."""
import copy,json,sqlite3,sys
from pathlib import Path
from apply import apply_rows, J, h, FLAG, RANKS, MODEL, FLOOR, POOL, STRICT, WINNER
proof=json.loads(Path(__file__).with_name('proof.json').read_text())
db=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('PRAGMA query_only=ON')
def rejects(f):
    try:f()
    except ValueError:return
    raise AssertionError('unsafe update unexpectedly accepted')
test_count=0
for t,z in zip(RANKS,proof['rank_rows'],strict=True):
    assert z['rank_table']==t
    rp,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(MODEL,)).fetchone()
    pp,=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,MODEL)).fetchone()
    F=proof['F_upper']
    r,p=apply_rows(rp,pp,proof,z,F)
    assert r[STRICT]==p['strict_recorded_representative']==WINNER and r[FLAG] and not p['coverage_complete']
    assert len(p['recorded_competitors'])==3 and all(x[2]==100 and x[3]==F for x in p['recorded_competitors'])
    rejects(lambda:apply_rows(rp+' ',pp,proof,z,F))
    rejects(lambda:apply_rows(rp,pp,proof,z,FLOOR))
    q=copy.deepcopy(proof);q['admission_untouched']=False
    rejects(lambda:apply_rows(rp,pp,q,z,F))
    q=copy.deepcopy(z);q['proposed_update_exact_bare_typed_and_proven_prior_alias'].pop()
    rejects(lambda:apply_rows(rp,pp,proof,q,F))
    q=copy.deepcopy(z); p0=json.loads(pp);p0['global_certified']=True;q['rank_pool_sha256']=h(J(p0))
    rejects(lambda:apply_rows(rp,J(p0),proof,q,F))
    q=copy.deepcopy(z);r0=json.loads(rp);r0['documented_candidates'][-1]['F'][1]=FLOOR;q['rank_sha256']=h(J(r0))
    rejects(lambda:apply_rows(J(r0),pp,proof,q,F))
    test_count+=7
print(f'{test_count} positive and negative guard cases passed')
