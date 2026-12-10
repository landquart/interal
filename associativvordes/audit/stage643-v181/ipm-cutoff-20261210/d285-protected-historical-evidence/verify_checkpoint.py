"""Read-only independent proof, view and immutable scope checks."""
import argparse,json,sqlite3
from pathlib import Path
from apply import sha,need,logical_hash,RANKS,TABLE,IDS,NEW,VIEW
p=argparse.ArgumentParser()
for k in ('index','receipt','proof'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
r=json.loads(a.receipt.read_bytes()); evidence=json.loads(a.proof.read_bytes())
need(sha(a.index)==r['physical_sha256'] and sha(a.proof)==r['proof_sha256'],'physical proof SHA')
with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
 need(d.execute('pragma quick_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'database integrity')
 need(logical_hash(d,{TABLE,NEW})==r['logical_sha256'],'logical checkpoint')
 got={i:json.loads(x) for i,x in d.execute(f'SELECT id,payload FROM {TABLE}') if i in IDS}
 need(got=={x['id']:x for x in evidence['historical_evidence']},'protected evidence replay equality')
 need(all(x['protected_unchanged'] and not x['admission_or_binding_change'] and not x['decisive_for_all_alternatives'] for x in got.values()),'protected state invariant')
 forms={(i,k):json.loads(x) for i,k,x in d.execute(f'SELECT census_id,source_slot,payload FROM {NEW}')}
 need(forms=={(x['census_id'],x['source'][2]):x for x in evidence['scope_overlays']},'exact joined formation evidence')
 need(d.execute(f'SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(len(forms)+1,),'preserve preceding documented scope')
 for t in RANKS:
  count,=d.execute("""SELECT count(*) FROM stage643_current_recorded_pool WHERE rank_table=?
       AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL""",(t,)).fetchone()
  need(count==r['scoped_national_winner_totals'][t],'unchanged rank census')
 for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes','rank_changes'):need(not r[k],k)
 print(json.dumps({'checkpoint':r['logical_sha256'],'protected_history_receipts':len(got),'formation_proofs_applied':len(forms),'canonical_membership_changes':0},sort_keys=True))
