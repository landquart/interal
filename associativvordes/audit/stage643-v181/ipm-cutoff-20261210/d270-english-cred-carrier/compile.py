"""Recompute exact carrier contrasts; apply.py pins the parent and all SQL payloads."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'/'cred'
v=json.loads(subprocess.check_output([sys.executable,str(d/'replay.py'),str(src),str(d/'raw.json')]))
assert v['membership_changes']==v['source_interval_changes']==0 and not v['coverage_complete']
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
old='stage643:model:cred:en:prefix:negative:in'
def lock(t,w,ks,sha):
 value,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 assert hashlib.sha256(value.encode()).hexdigest()==sha,(t,w,ks)
 return [t,w,list(ks),sha]
rows=[]
assert len(v['exact_heads_and_protected_senses'])==len(v['exact_separate_routes'])==5
for t,r in sorted(v['original_both_projections'].items()):
 assert set(v['exact_separate_routes'])=={x[1] for x in r['all_original_records']}
 a=[lock(tb,'rank_table=? AND model=?',(t,old),h) for tb,h in sorted(r['old_archives'].items())]
 a.extend(lock('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,int(n)),s['event_SHA']) for n,s in sorted(r['owner_originals'].items()))
 a.extend(lock('stage643_v181_reconciled_census','id=?',(z['census']['census_key'],),z['census']['census_sha']) for z in v['exact_heads_and_protected_senses'].values() if z['census'])
 a.extend(lock('membership','id=?',(k,),z['record_sha256']) for k,z in v['current_owner'].items())
 f=v['documented_floor']
 rows.append(dict(rank_table=t,model=v['model'],winner=v['documented_incumbent'],F=[f,f],
     live_rank_sha256=r['live_rank_SHA'],live_q_sha256=r['live_pool_SHA'],live_edges=[],
     archive_locks=a,recorded_only=True,coverage_complete=False,global_certified=False,
     maximum_possible_F=0.0,proof=dict(owner_archive=r,carrier_evidence=v['exact_separate_routes'],
     dictionary_extract_SHA=v['dictionary_extract_SHA'],publisher_evidence=v['publisher_evidence'],
     no_routed_comparator_for_this_model=True,no_frequency_value_changed_or_zero_imputed=True)))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
