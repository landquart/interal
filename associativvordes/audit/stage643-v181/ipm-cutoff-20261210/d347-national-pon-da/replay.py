"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='b7e4d4bafa23950eb309018e8ac418aac2dc3b11a96557c70bd77e595c35222b'
PHYSICAL='f0fcbe05cc5429598e396cbb1bd3cfcd06a58c9f7225b4de71941d8e131c35c9'
K='stage643_v181_reconciled_census'
OLD='stage643_v346_effective_scope_formation'
OLDTAB='stage643_v346_national_formation_scope_overlay'
NEW='stage643_v347_national_formation_scope_overlay'
V='stage643_v347_effective_scope_formation'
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
CAT='stage643_v347_development_model_registry'
PREVCAT='stage643_v346_development_model_registry'
EXPECTED={(10807,0,0),(10807,1,1),(70832,0,0)}
def make_packet(db):
 out=[]
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];raw=get(db,K,cid); j=json.loads(raw)
  slot=p['view_slot']; a=j['slots'][slot]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source']==p['source'] and not a['holds']
  assert j['family']==p['family'] and j['language']=='de'
  assert (*a['source'][1:3],slot) in EXPECTED
  prior, prior_model, prior_state=by_view(db,OLD,cid,slot)
  assert (prior_model,prior_state)==(None,'undecided')
  assert (h(prior) if prior else None)==p['prior_overlay_sha256']
  assert set(p['prior_rank_comparison'])=={'stage643_model_rank','stage643_working_rank'}
  for table,r in p['prior_rank_comparison'].items():
   rank_raw,=db.execute(f'SELECT payload FROM {table} WHERE model=?',(r['comparator'],)).fetchone()
   assert h(rank_raw)==r['payload_sha256']
   rank=json.loads(rank_raw)
   assert rank['frequency_bounds'][0]==r['lower']
   assert [y for y in rank['open_external_competitors'] if y[0]==p['reference']]==[[p['reference'],r['upper']]]
   assert r['strict_dominance_within_matching_recorded_edge']==(r['upper']<r['lower'])
  for scope, digest, mid in p.get('existing_model_locks',[]):
   r=db.execute('SELECT family, language, payload FROM membership WHERE id=?',(scope,)).fetchone()
   assert r[:2]==(p['family'],'de') and h(r[2])==digest
   m=json.loads(r[2])
   assert m['documented_model']==p['model']==mid and m['documented_first_component']=='-t-:lexicalized_participle'
   assert db.execute('SELECT family, language FROM model WHERE id=?',(mid,)).fetchone()==(p['family'],'de')
  if not p['model'].startswith('stage643:development-model:'): assert p['existing_model_locks']
  assert all(q[0].startswith('https://') for q in p['sources'])
  out.append(dict(p,disposition='documented_development_formation_separate_admission',
    proposed_model=p['model'],raw_glosses=a['glosses'],prior_documentary_overlay=json.loads(prior) if prior else None,
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=False,old_rank_comparator_preserved=True)))
 assert {(*r['source'][1:3],r['view_slot']) for r in out}==EXPECTED and len(out)==3
 return out
def run(base,out):
 assert sha(base) in {PHYSICAL,'d12b6770cbe044338f828bef4b3c3fdd022ab429d81e6fe0f45904216764c1d1'},'unverified D346N parent'
 q=counts(base,OLD); assert q=={'en':75,'de':22}
 out.mkdir()
 idx=out/'D347N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  rows=make_packet(db)
  models=json.loads((CURRENT/'models.json').read_text(encoding='utf-8'))
  assert len(models)==1 and set(models)=={r['proposed_model'] for r in rows if r['proposed_model'].startswith('stage643:development-model:')}
  db.execute(f'CREATE TABLE {CAT}(id TEXT PRIMARY KEY NOT NULL,payload TEXT NOT NULL) WITHOUT ROWID')
  for mid,m in sorted(models.items()):
   pivot=mid.rsplit(':',1)[1]
   assert m['canonical_id'] is None and m['frequency'] is None and m['representative'] is None
   assert not db.execute("SELECT id FROM model WHERE language='de' AND family=? AND instr(id,?)",(m['family'],pivot)).fetchone()
   for table, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' AND name GLOB 'stage643_v*_development_model_registry'"):
    assert not db.execute(f'SELECT 1 FROM orig."{table}" WHERE id=?',(mid,)).fetchone()
   for cid, expected, model_id in m['owner_contrast_locks']:
    r=db.execute('SELECT family, language, payload FROM membership WHERE id=?',(cid,)).fetchone()
    assert r[:2]==(m['family'],'de') and h(r[2])==expected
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
 after=counts(tmp,V);assert after=={'en':75,'de':19}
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
