"""Verify an existing reproducible checkpoint without editing the index or source lists."""
from argparse import ArgumentParser
import hashlib,json,re,sqlite3
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash,RANKS

def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(value,what):
 if not value:raise SystemExit(what)
def main():
 a=ArgumentParser()
 for k in ('index','receipt','proof'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--ledger',required=True)
 p=a.parse_args()
 require(re.fullmatch(r"stage643_exact_national_recorded_rosters_d[0-9]+",p.ledger),"invalid ledger identifier")
 r=json.loads(p.receipt.read_bytes());proof=json.loads(p.proof.read_bytes())
 require(sha(p.index)==r['physical_sha256'] and sha(p.proof)==r['proof_sha256'],'checkpoint/proof bytes changed')
 cols={'stage643_current_recorded_pool',*RANKS,p.ledger,'stage643_national_history_evidence'}
 with sqlite3.connect(p.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  require(db.execute('pragma quick_check').fetchall()==[('ok',)],'bad database')
  require(logical_hash(db,cols)==r['logical_sha256'],'logical snapshot drift')
  h=proof['historical_evidence']
  got,=db.execute("SELECT payload FROM stage643_national_history_evidence WHERE id=?",(h['finding']['scope'],)).fetchone()
  require(json.loads(got)==h and h['protected_unchanged'] and not h['admission_or_binding_change'],'exact evidence-only history receipt')
  expected={(v['rank_table'],v['model']):v for v in proof['records']}
  actual={(rank,model):json.loads(raw) for rank,model,raw in db.execute(f'SELECT rank_table,model,payload FROM "{p.ledger}"')}
  require(expected==actual,'exact proof ledger drift')
  for t in RANKS:
   q=db.execute("""SELECT count(*) FROM stage643_current_recorded_pool WHERE rank_table=?
       AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL""",(t,)).fetchone()[0]
   require(q==r['scoped_national_winner_totals'][t],'national model census drift')
   require(all(v['maximum_possible_F']<v['F'][0] and v['recorded_only'] and not v['coverage_complete'] and not v['global_certified'] for v in actual.values()),'improper scope or ceiling')
 require(not any(r.get(k,False) for k in ('complete','global_certified','production_changed','membership_changes','source_interval_changes')),'unexpected write scope')
 print(json.dumps({'checkpoint':r['logical_sha256'],'physical':r['physical_sha256'],'verified_records':len(actual),'national_winners':r['scoped_national_winner_totals'],'recorded_only':True},sort_keys=True))
if __name__=='__main__':main()
