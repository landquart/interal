"""Preserve checked attestations and precise blockers without widening frozen senses."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C.parent))
from apply_bounds import J,logical_hash,sha
PHYSICAL={'b949ef046122565a70411aed4194616d45c9596e39940e4b92caa59bb51f53b8','6baba5d70d0111f697b78f091f133f6ed4cd71677f17d444051533e2100f8de1'}
PARENT='97280640d354c016403ef06cfc130e1b4d3101d58c21d1c85a389464c4df7337'
OLD='stage643_v387_national_formation_scope_overlay'
VIEW='stage643_v387_effective_scope_formation'
CENSUS='stage643_v181_reconciled_census'
TABLE='stage643_v388_national_bounded_evidence'
EXACT={(146610,0),(88778,0),(527868,0),(44349,5)}
def counts(db):
 return json.loads(subprocess.check_output([sys.executable,str(C/'census.py'),str(db),VIEW]))['exact_unresolved_scope_counts']
def h(r):return hashlib.sha256(r.encode()).hexdigest()
def run(base,out):
 assert sha(base) in PHYSICAL
 assert counts(base)=={'en':36,'de':7}
 evidence=json.loads((C/'loci.json').read_text())
 assert len(evidence)==4 and {tuple(p['source_key']) for p in evidence}==EXACT
 out.mkdir()
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 rows=[]
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLD})==PARENT
  db.execute(f'CREATE TABLE {TABLE}(census_id TEXT NOT NULL, source_slot INT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (census_id,source_slot), FOREIGN KEY(census_id) REFERENCES {CENSUS}(id)) WITHOUT ROWID')
  status={}
  for cid,ix,model,state,overlay in db.execute(f'SELECT census_id,source_slot,exact_whole_slot_model,exact_whole_slot_status,development_overlay FROM {VIEW}'):
   if (cid,ix) in {(r['census_id'],r['source_slot']) for r in evidence}:
    assert (cid,ix) not in status
    status[cid,ix]=(model,state,overlay)
  for p in evidence:
   cid,ix=p['census_id'],p['source_slot']
   raw,=db.execute(f'SELECT payload FROM {CENSUS} WHERE id=?',(cid,)).fetchone()
   j=json.loads(raw); slot=j['slots'][ix]
   assert h(raw)==p['prior_census_sha256'] and j['family']=='et11:family:'+p['family'] and j['language']=='en'
   assert j['reference']==p['ref'] and slot['source']==p['source'] and slot['source'][1:3]==p['source_key'] and not slot['holds']
   assert status[cid,ix]==(None,'undecided',None)
   assert p['sources'] and all(url.startswith('https://') for url,_ in p['sources'])
   for t,r in p['locked_rank_payloads'].items():
    assert t in {'stage643_model_rank','stage643_working_rank'}
    rank,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(r['model'],)).fetchone()
    assert h(rank)==r['sha256']
    assert [z for z in json.loads(rank)['open_external_competitors'] if z[0]==p['ref']]==r['recorded_edges']
   row=dict(p,raw_glosses=slot['glosses'],whole_scope_open=True,development_only=True,rank_changed=False,membership_admitted=False,frequency_changed=False)
   rows.append(row)
   db.execute(f'INSERT INTO {TABLE} VALUES (?,?,?)',(cid,ix,J(row)))
  db.commit()
  prior_schema=dict(db.execute('SELECT name,sql FROM orig.sqlite_master WHERE sql IS NOT NULL'))
  new_schema=dict(db.execute('SELECT name,sql FROM main.sqlite_master WHERE sql IS NOT NULL'))
  assert set(new_schema)-set(prior_schema)=={TABLE}
  assert all(new_schema[k]==v for k,v in prior_schema.items())
  for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  logic=logical_hash(db,{OLD,TABLE})
 after=counts(tmp); assert after=={'en':36,'de':7}
 target=out/'D388N.sqlite'
 os.replace(tmp,target)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,physical_sha256=sha(target),
   canonical_membership_changes=0,rank_changes=0,source_interval_changes=0,production_changed=False,
   global_certified=False,complete=False,exact_atomic_overlays=4,resolved_whole_scopes=0,open_by_language=after,
   changed_tables={TABLE:4},formation_view=VIEW,integrity_check='ok',foreign_key_check='ok',scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(logic)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args()
 run(a.database,a.out)
