"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='8afb5ef7725b6a7d157b8ac6d7b8e38907b0f1d81ae7443ab9ec262b8a6b812f'
PHYSICAL='6ba8bdc7cf0c2dc76159ecd33c7b9067609816b04e2327df9bc1b63574022b96'
K='stage643_v181_reconciled_census'
OLD='stage643_v381_effective_scope_formation'
OLDTAB='stage643_v381_national_formation_scope_overlay'
NEW='stage643_v382_national_formation_scope_overlay'
V='stage643_v382_effective_scope_formation'
CURRENT=Path(__file__).resolve().parent
def h(v):return hashlib.sha256(v.encode()).hexdigest()
def get(db,t,k):
 data,=db.execute(f'SELECT payload FROM {t} WHERE id=?',(k,)).fetchone()
 return data
def by_view(db,v,c,i):
 return db.execute(f'SELECT development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM {v} WHERE census_id=? AND source_slot=?',(c,i)).fetchone()
def bounded_view(db,v,c):
 rows=db.execute(f"""WITH tracked AS MATERIALIZED (SELECT * FROM {v})
    SELECT source_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status
    FROM tracked WHERE census_id=? ORDER BY source_slot""",(c,))
 out={}
 for i,o,m,z in rows:
  assert i not in out
  out[i]=(o,m,z)
 return out
def counts(path,v):
 q=json.loads(subprocess.check_output([sys.executable,str(CURRENT/'census.py'),str(path),v]))
 return q['exact_unresolved_scope_counts']
CAT='stage643_v382_development_model_registry'
PREVCAT='stage643_v381_development_model_registry'
EXPECTED={(31013,4,7),(11264,0,11)}
DISPOSITIONS={'documented_different_branch_from_target_family','documented_historical_scope_boundary'}
def make_packet(db):
 out=[]; old_by_id={}
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];
  if cid not in old_by_id: old_by_id[cid]=bounded_view(db,OLD,cid)
  exact=old_by_id[cid]
  raw=get(db,K,cid); j=json.loads(raw)
  slot=p['view_slot']; a=j['slots'][slot]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source']==p['source'] and not a['holds']
  assert j['family']==p['family'] and j['language']=='en'
  assert (*a['source'][1:3],slot) in EXPECTED
  prior, prior_model, prior_state=exact[slot]
  assert (prior_model,prior_state)==(None,'undecided')
  assert (h(prior) if prior else None)==p['prior_overlay_sha256']
  assert set(p['prior_rank_comparison'])=={'stage643_model_rank','stage643_working_rank'}
  for table,r in p['prior_rank_comparison'].items():
   rank_raw,=db.execute(f'SELECT payload FROM {table} WHERE model=?',(r['contrast'],)).fetchone()
   assert h(rank_raw)==r['payload_sha256']
   rank=json.loads(rank_raw)
   edge=[y for y in rank['open_external_competitors'] if y[0]==p['reference']]
   assert edge==r['head_edges']

   assert rank['frequency_bounds'][0]==r['floor_F'] and not rank['coverage_complete']
  assert p['model'] is None
  assert db.execute('SELECT 1 FROM model WHERE id=?',(p['comparison_model'],)).fetchone()
  assert p['outcome'] in DISPOSITIONS

  for table,key,digest in p['locks']:
   assert table in {'model','membership','stage643_v342_development_model_registry'} and h(get(db,table,key))==digest
  for ix,src,hh,mm,st in p['other_slots']:
   ov,mod,status=exact[ix]
   assert j['slots'][ix]['source']==src and ((h(ov) if ov else None),mod,status)==(hh,mm,st)
  assert all(q[0].startswith('https://') for q in p['sources'])
  out.append(dict(p,disposition=p['outcome'],
    proposed_model=p['model'],raw_glosses=a['glosses'],prior_documentary_overlay=json.loads(prior) if prior else None,
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=p['outcome']=='documented_historical_scope_boundary',old_rank_comparator_preserved=True)))
 assert {(*r['source'][1:3],r['view_slot']) for r in out}==EXPECTED and len(out)==2
 return out
def run(base,out):
 assert sha(base) in {PHYSICAL,'b71f88d9e8a34520e68cbc2406e89e86c4a72d4aa224dbcb570ef1d0dfbe0981'},'unverified D381N parent'
 q=counts(base,OLD); assert q=={'en':41,'de':8}
 out.mkdir()
 idx=out/'D382N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  rows=make_packet(db)
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,development_model TEXT,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  for row in rows:
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),row['view_slot'],row['proposed_model'],J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   WITH prior AS MATERIALIZED (SELECT * FROM {OLD})
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          COALESCE(p.development_model,c.exact_whole_slot_model) AS exact_whole_slot_model,
          CASE WHEN p.payload IS NOT NULL AND json_extract(p.payload,'$.disposition')='documented_different_branch_from_target_family' THEN 'documented_different_branch_from_target_family' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
   FROM prior c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  for row in rows:
   cid=row['census_id']; new_local=bounded_view(db,V,cid)
   st=row['disposition'] if row['disposition']=='documented_different_branch_from_target_family' else 'undecided'
   assert new_local[row['view_slot']]==(J(row),row['proposed_model'],st)
  assert db.execute(f"""WITH n AS MATERIALIZED (SELECT * FROM {V}), p AS MATERIALIZED (SELECT * FROM {OLD}) SELECT count(*) FROM n JOIN p USING(census_id,source_slot)
     WHERE n.exact_whole_slot_model IS NOT p.exact_whole_slot_model
        OR n.exact_whole_slot_status IS NOT p.exact_whole_slot_status
        OR n.development_overlay IS NOT p.development_overlay""").fetchone()==(2,)
  for row in rows:
   cid=row['census_id']; new_local=bounded_view(db,V,cid); old_local=bounded_view(db,OLD,cid)
   for ix,*_ in row['other_slots']:
    assert new_local[ix]==old_local[ix]
  logic=logical_hash(db,{NEW})
 after=counts(tmp,V);assert after=={'en':40,'de':8}
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=2,resolved_whole_scopes=1,open_by_language=after,
    changed_tables={NEW:2},development_models_added=[],new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
