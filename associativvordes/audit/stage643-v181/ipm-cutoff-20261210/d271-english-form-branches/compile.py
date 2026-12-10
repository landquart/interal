"""Recompute exact FORM roster proofs from the current immutable input and evidence."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
def load(t,w,ks):
 value,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(value),hashlib.sha256(value.encode()).hexdigest()
def lock(t,w,ks,sha):
 assert load(t,w,ks)[1]==sha
 return [t,w,list(ks),sha]
def replay(e,files):return json.loads(subprocess.check_output([sys.executable,str(d/e/'replay.py'),str(src),*[str(f) for f in files]]))
rows=[]
v=replay('reformatio',[d/'reformatio'/'raw.json'])
assert v['membership_changes']==v['source_interval_changes']==0 and not v['coverage_complete']
old='stage643:model:form:en:prefix:back:re'; qs='rank_table=? AND model=?'
for t,r in sorted(v['original_both_projections'].items()):
 assert set(v['exact_separate_routes'])=={x[1] for x in r['all_original_records']}
 a=[lock(tb,qs,(t,old),h) for tb,h in sorted(r['old_archives'].items())]
 a.extend([lock(O,'legacy_model=? AND revision=?',(old,126),v['owner_event_SHA']),lock(Q,qs,(t,old),r['legacy_live_pool_SHA'])])
 a.extend(lock(C,'id=?',(z['census']['census_key'],),z['census']['census_sha']) for z in v['exact_heads_and_protected_senses'].values() if z['census'])
 a.extend(lock('membership','id=?',(k,),z['record_sha256']) for k,z in v['current_owner'].items())
 rows.append(dict(rank_table=t,model=v['model'],winner=v['documented_incumbent'],F=v['documented_interval'],
     live_rank_sha256=r['live_rank_SHA'],live_q_sha256=r['live_pool_SHA'],live_edges=[],held_edges=[],new_edges=[],
     archive_locks=a,recorded_only=True,coverage_complete=False,global_certified=False,
     maximum_possible_F=0.0,proof=dict(owner_archive=r,carrier_evidence=v['exact_separate_routes'],
     dictionary_extract_SHA=v['dictionary_extract_SHA'],publisher_evidence=v['publisher_evidence'],
     no_routed_comparator_for_this_model=True,no_frequency_value_changed_or_zero_imputed=True)))
p=d/'pooled'
a=replay('pooled',[p/'native.json',sys.argv[2],*[p/(s+'.json') for s in ('extra-bnc','extra-uk','bnc-plurals','uk-plurals','bnc-phyto','uk-phyto')]])
assert a['no_membership_or_frequency_mutation'] and len(a['rows'])==4
oldmodels={'transformatio':('prefix:across:trans',126),'-ative':('prefix:direction:in',159)}
for k in a['rows']:
 t=k['rank_table']; m=k['model'];old,rev=oldmodels[m.split(':')[-1]];old='stage643:model:form:en:'+old
 li=[lock(tb,qs,(t,old),sha) for tb,sha in sorted(k['archived'].items())]
 li.extend([lock(O,'legacy_model=? AND revision=?',(old,rev),k['owner_event_sha256']),lock(Q,qs,(t,old),k['predecessor_q_sha256']),lock(t,'model=?',(old,),k['predecessor_rank_sha256'])])
 q,_=load(Q,qs,(t,m)); live=k['previous_exact_live_edges']; held=q['unbounded_or_overlapping_recorded_competitors']; assert q['recorded_competitors']==held==live
 new=[z[:3]+[k['source_proofs'][z[1]]['F_max']] for z in held]
 assert all(z[-1] <= k['maximum_possible_F'] < k['F_lower'] for z in new)
 rows.append(dict(rank_table=t,model=m,winner=k['winner'],F=k['F'],live_rank_sha256=k['live_rank_sha256'],
     live_q_sha256=k['live_q_sha256'],live_edges=live,held_edges=held,new_edges=new,archive_locks=li,
     recorded_only=True,coverage_complete=False,global_certified=False,maximum_possible_F=k['maximum_possible_F'],proof=k))
assert len(rows)==6
print(json.dumps(dict(records=sorted(rows,key=lambda x:(x['rank_table'],x['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
