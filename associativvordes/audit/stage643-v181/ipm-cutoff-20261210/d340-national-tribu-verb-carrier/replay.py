"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='befafe11602387f804a7170b9bb2af14185165b74118afd00415b0a1d15140d1'
PHYSICAL='f41bb557fd2bb0f9f92ba2aeb3596f96a8654b8bd517b3596faa40f2bf5446d1'
K='stage643_v181_reconciled_census'
OLD='stage643_v339_effective_scope_formation'
OLDTAB='stage643_v339_national_formation_scope_overlay'
NEW='stage643_v340_national_formation_scope_overlay'
V='stage643_v340_effective_scope_formation'
CURRENT=Path(__file__).resolve().parent
def h(v):return hashlib.sha256(v.encode()).hexdigest()
def get(db,t,k):
 data,=db.execute(f'SELECT payload FROM {t} WHERE id=?',(k,)).fetchone()
 return data
def by_view(db,v,c,i):
 return db.execute(f'SELECT development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM {v} WHERE census_id=? AND source_slot=?',(c,i)).fetchone()
def counts(path,v):
 q=json.loads(subprocess.check_output([sys.executable,str(CURRENT/'census.py'),str(path),v]))
 return q['exact_unresolved_scope_counts']
CAT='stage643_v340_development_model_registry'
PREVCAT='stage643_v339_development_model_registry'
EXPECTED={(133176,0),(675502,0),(259445,0)}
def make_packet(db):
 out=[]
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];raw=get(db,K,cid); j=json.loads(raw)
  slot=p['view_slot']; a=j['slots'][slot]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source']==p['source'] and not a['holds']
  assert j['family']==p['family'] and j['language']=='en'
  assert tuple(a['source'][1:3]) in EXPECTED and a['source'][2]==slot
  prior, prior_model, prior_state=by_view(db,OLD,cid,slot)
  assert (prior_model,prior_state)==(None,'undecided')
  assert prior is None
  if a['source'][1]==133176:
   other=j['slots'][1]
   assert other['holds'] and other['status']=='prior_exact_scope_hold'
   assert by_view(db,OLD,cid,1)==(None,None,'prior_exact_scope_hold')
  if a['source'][1]==259445:
   historical=get(db,'stage643_v162_documented_prefix_candidates',a['v162_prefix_candidate_id'])
   assert h(historical)==p['preserved_candidate_sha256']
   older=json.loads(historical)
   assert older['source']==a['source'] and older['base_model'].endswith(':attributum')
   assert older['source_formation']['literal']=='From mis- + attribute.'
  assert all(q[0].startswith('https://') for q in p['sources'])
  out.append(dict(p,disposition='documented_development_formation_separate_admission',
    proposed_model=p['model'],raw_glosses=a['glosses'],prior_documentary_overlay=json.loads(prior) if prior else None,
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=False,old_rank_comparator_preserved=True)))
 assert {tuple(r['source'][1:3]) for r in out}==EXPECTED and len(out)==3
 return out
def run(base,out):
 assert sha(base)==PHYSICAL,'unverified D339N parent'
 q=counts(base,OLD); assert q=={'en':88,'de':22}
 out.mkdir()
 idx=out/'D340N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB,PREVCAT})==PARENT
  rows=make_packet(db)
  models=json.loads((CURRENT/'models.json').read_text(encoding='utf-8'))
  assert len(models)==1 and set(models)=={r['proposed_model'] for r in rows}
  db.execute(f'CREATE TABLE {CAT}(id TEXT PRIMARY KEY NOT NULL,payload TEXT NOT NULL) WITHOUT ROWID')
  for mid,m in sorted(models.items()):
   pivot=mid.rsplit(':',1)[1]
   assert m['canonical_id'] is None and m['frequency'] is None and m['representative'] is None
   assert not db.execute("SELECT id FROM model WHERE language='en' AND family=? AND instr(id,?)",(m['family'],pivot)).fetchone()
   for table, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' AND name GLOB 'stage643_v*_development_model_registry'"):
    assert not db.execute(f'SELECT 1 FROM orig."{table}" WHERE id=?',(mid,)).fetchone()
   for cid, expected, model_id in m['owner_contrast_locks']:
    r=db.execute('SELECT family, language, payload FROM membership WHERE id=?',(cid,)).fetchone()
    assert r[:2]==(m['family'],'en') and h(r[2])==expected
    assert json.loads(r[2])['documented_model']==model_id
   db.execute(f'INSERT INTO {CAT} VALUES (?,?)',(mid,J(m)))
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,development_model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  for row in rows:
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),row['view_slot'],row['proposed_model'],J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          COALESCE(p.development_model,c.exact_whole_slot_model) AS exact_whole_slot_model,
          CASE WHEN p.development_model IS NOT NULL THEN 'development_documented_formation_admission_pending' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
   FROM {OLD} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  for row in rows:
   assert by_view(db,V,row['census_id'],row['view_slot'])==(J(row),row['proposed_model'],'development_documented_formation_admission_pending')
  assert db.execute(f"""WITH n AS MATERIALIZED (SELECT * FROM {V}), p AS MATERIALIZED (SELECT * FROM {OLD}) SELECT count(*) FROM n JOIN p USING(census_id,source_slot)
     WHERE n.exact_whole_slot_model IS NOT p.exact_whole_slot_model
        OR n.exact_whole_slot_status IS NOT p.exact_whole_slot_status
        OR n.development_overlay IS NOT p.development_overlay""").fetchone()==(3,)
  logic=logical_hash(db,{NEW,CAT})
 after=counts(tmp,V);assert after=={'en':85,'de':22}
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=3,resolved_whole_scopes=3,open_by_language=after,
    changed_tables={NEW:3,CAT:1},development_models_added=sorted(models),new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
