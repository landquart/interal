"""Independent witness: same immutable candidates, one group in both projections."""
import argparse,json,sqlite3
from pathlib import Path
from apply import sha,need,logical_hash,RANKS,NEW,FORM,SOURCE,GROUP,BIND
p=argparse.ArgumentParser()
for k in ('index','receipt','proof'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
r=json.loads(a.receipt.read_bytes()); evidence=json.loads(a.proof.read_bytes())
need(sha(a.index)==r['physical_sha256'] and sha(a.proof)==r['proof_sha256'],'physical proof SHA')
with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
 need(d.execute('pragma quick_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'database integrity')
 need(logical_hash(d,{NEW})==r['logical_sha256'],'logical checkpoint')
 x,=evidence['aliases']
 alias,canonical=x['alias'],x['canonical']
 need(d.execute(f'SELECT alias_model_id,canonical_model_id FROM {NEW}').fetchall()==[(alias,canonical)],'exact single alias')
 counts=dict(d.execute(f"SELECT language,count(*) FROM {GROUP} WHERE language IN ('en','de','ru') GROUP BY language"))
 need(counts==evidence['national_effective_group_counts']==r['national_effective_group_totals'],'deduplicated model-view counts')
 need(d.execute(f'SELECT count(*) FROM {FORM}').fetchone()==d.execute(f'SELECT count(*) FROM {SOURCE}').fetchone(),'scope denominator unchanged')
 need(d.execute(f'SELECT COUNT(*) FROM {BIND} WHERE effective_model_id=?',(canonical,)).fetchone()==(2,),'separate admitted lexical hypotheses')
 for t in RANKS:
  count,=d.execute("SELECT COUNT(*) FROM stage643_current_recorded_pool WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()
  need(count==r['scoped_national_winner_totals'][t],'unchanged rank census')
 for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes','rank_changes'):need(not r[k],k)
 print(json.dumps({'checkpoint':r['logical_sha256'],'model_identity_alias_count':1,'canonical_membership_changes':0,'effective_group_counts':counts},sort_keys=True))
