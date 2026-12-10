"""Read-only independent proof, view and immutable scope checks."""
import argparse,json,sqlite3
from pathlib import Path
from apply import sha,need,logical_hash,RANKS,TABLE,VIEW
p=argparse.ArgumentParser()
for k in ('index','receipt','proof'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
r=json.loads(a.receipt.read_bytes()); evidence=json.loads(a.proof.read_bytes())
need(sha(a.index)==r['physical_sha256'] and sha(a.proof)==r['proof_sha256'],'physical proof SHA')
with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
 need(d.execute('pragma quick_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'database integrity')
 need(logical_hash(d,{TABLE})==r['logical_sha256'],'logical checkpoint')
 got={i:json.loads(x) for i,x in d.execute(f'SELECT census_id,payload FROM {TABLE}')}
 need(got=={x['census_id']:x for x in evidence['scope_overlays']},'exact replay scope equality')
 need(d.execute(f"SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL").fetchone()==(1,),'only one whole exact scope')
 for t in RANKS:
  count,=d.execute("""SELECT count(*) FROM stage643_current_recorded_pool WHERE rank_table=?
       AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL""",(t,)).fetchone()
  need(count==r['scoped_national_winner_totals'][t],'unchanged rank census')
 for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes','rank_changes'):need(not r[k],k)
 print(json.dumps({'checkpoint':r['logical_sha256'],'verified_documentary_scope_evidence':len(got),'whole_exact_formation_scopes':1,'canonical_membership_changes':0},sort_keys=True))
