"""Read-only independent proof, view and immutable scope checks."""
import argparse,json,sqlite3
from pathlib import Path
from apply import sha,need,logical_hash,RANKS,NEW,VIEW,IMPACT
p=argparse.ArgumentParser()
for k in ('index','receipt','proof'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
r=json.loads(a.receipt.read_bytes()); evidence=json.loads(a.proof.read_bytes())
need(sha(a.index)==r['physical_sha256'] and sha(a.proof)==r['proof_sha256'],'physical proof SHA')
with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
 need(d.execute('pragma quick_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'database integrity')
 need(logical_hash(d,{NEW,IMPACT})==r['logical_sha256'],'logical checkpoint')
 forms={(i,k):json.loads(x) for i,k,x in d.execute(f'SELECT census_id,source_slot,payload FROM {NEW}')}
 need(forms=={(x['census_id'],x['view_slot']):x for x in evidence['scope_overlays']},'exact joined formation evidence')
 need(d.execute(f'SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(161+sum(x['disposition']=='exact_formation_documented_admission_separate' for x in forms.values()),),'preserve preceding documented scope')
 need(d.execute(f"SELECT count(*) FROM {VIEW} WHERE exact_whole_slot_status='documented_different_branch_from_target_family' AND exact_whole_slot_model IS NULL").fetchone()==(17,),'wrong-model scopes only, never head pruning')
 impact={(i,j,k):json.loads(s) for i,j,k,s in d.execute(f'SELECT * FROM {IMPACT}')}
 need(impact=={(x['census_id'],x['source_slot'],x['rank_table']):x for x in evidence['recorded_rank_impact']['records']},'locked prior scoped ranking audit')
 for t in RANKS:
  count,=d.execute("""SELECT count(*) FROM stage643_current_recorded_pool WHERE rank_table=?
       AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL""",(t,)).fetchone()
  need(count==r['scoped_national_winner_totals'][t],'unchanged rank census')
 for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes','rank_changes'):need(not r[k],k)
 print(json.dumps({'checkpoint':r['logical_sha256'],'formation_proofs_applied':r['formation_proofs_applied'],'different_branch_scope_count':r['different_branch_scope_count'],'canonical_membership_changes':0},sort_keys=True))
