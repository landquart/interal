"""Read-only independent proof, view and immutable scope checks."""
import argparse,json,sqlite3
from pathlib import Path
from apply import sha,need,logical_hash,RANKS,NEW
p=argparse.ArgumentParser()
for k in ('index','receipt','proof'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
r=json.loads(a.receipt.read_bytes()); evidence=json.loads(a.proof.read_bytes())
need(sha(a.index)==r['physical_sha256'] and sha(a.proof)==r['proof_sha256'],'physical proof SHA')
with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
 need(d.execute('pragma quick_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'database integrity')
 need(logical_hash(d,{NEW})==r['logical_sha256'],'logical checkpoint')
 paired={(i,k,t):json.loads(x) for i,k,t,x in d.execute(f'SELECT census_id,source_slot,rank_table,payload FROM {NEW}')}
 need(paired=={(x['census_id'],x['source_slot'],x['rank_table']):x for x in evidence['records']},'exact paired proofs')
 need(all(x['no_top5_counterfactual_acceptance_asserted'] and not x['global_certified'] for x in paired.values()),'no global inference')
 for t in RANKS:
  count,=d.execute("""SELECT count(*) FROM stage643_current_recorded_pool WHERE rank_table=?
       AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL""",(t,)).fetchone()
  need(count==r['scoped_national_winner_totals'][t],'unchanged rank census')
 for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes','rank_changes'):need(not r[k],k)
 print(json.dumps({'checkpoint':r['logical_sha256'],'documentary_scope_rank_checks':len(paired),'canonical_membership_changes':0},sort_keys=True))
