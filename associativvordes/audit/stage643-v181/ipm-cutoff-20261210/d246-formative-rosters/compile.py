"""Combine independently checked recorded-roster proposals without mutating decisions."""
from pathlib import Path
import json,subprocess,sys
from project import replay
P=Path(__file__).resolve().parent
base=Path(sys.argv[1])
rr=json.loads(subprocess.check_output([sys.executable,str(P/'scrib-rid.py'),str(base),str(P/'evidence/scrib-rid-dictionary.json')]))
olds={'stage643:model:scrib:en:latin-pivot:inscriptio':'stage643:model:scrib:en:prefix:direction:in',
      'stage643:model:rid:en:latin-pivot:derisio':'stage643:model:rid:en:prefix:down:de'}
allrows=replay(base); holds=[]
for r in rr:
 m=r['model'];t=r['rank_table']
 if m not in olds:
  assert not r['proved_exact_recorded_pool']
  holds.append(r); continue
 assert r['proved_exact_recorded_pool'] and r['maximum_possible_F']<r['F'][0]
 old=olds[m]
 locks=[[table,'rank_table=? AND model=?',[t,old],h] for table,h in sorted(r['old_archive_sha256'].items())]
 locks += [['stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',[int(rev),old],h] for rev,h in sorted(r['owner_hashes'].items())]
 locks += [['stage643_current_recorded_pool','rank_table=? AND model=?',[t,old],r['surviving_parent_pool_sha256']]]
 locks += [['stage643_v181_reconciled_census','id=?',[z['source']['census_id']],z['source']['census_sha256']] for z in r['archived_edges']]
 allrows.append(dict(rank_table=t,model=m,winner=r['winner'],F=r['F'],live_rank_sha256=r['current_rank_sha256'],
  live_q_sha256=r['current_pool_sha256'],live_edges=r['live_edges'],recorded_only=True,coverage_complete=False,global_certified=False,
  archive_locks=locks,maximum_possible_F=r['maximum_possible_F'],proof=r))
assert len(allrows)==6 and len(holds)==2
print(json.dumps({'records':sorted(allrows,key=lambda x:(x['rank_table'],x['model'])),'recorded_only':True,'holds':holds},sort_keys=True,ensure_ascii=False,indent=2))
