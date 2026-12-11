"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='c41e2d1271d46937c5874d2bffe7478378381df4f8cb161ff26d6bc5cb39737c'
PHYSICAL='954a724c0a8e20a8102cfdda928b524a679cdf6f3f02c73815059062833c9cb2'
K='stage643_v181_reconciled_census'
OLD='stage643_v372_effective_scope_formation'
OLDTAB='stage643_v372_national_formation_scope_overlay'
NEW='stage643_v373_national_formation_scope_overlay'
V='stage643_v373_effective_scope_formation'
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
CAT='stage643_v373_development_model_registry'
PREVCAT='stage643_v372_development_model_registry'
EXPECTED={(9714,0,0),(9714,1,1)}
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
   assert not [y for y in rank['open_external_competitors'] if y[0]==p['reference']]
   assert db.execute(f'SELECT payload FROM {table} WHERE model=?',(p['model'],)).fetchone() is None
   assert r['development_edge'] is None and r['contrast_exact_head_edge'] is None and r['strict_dominance_within_matching_recorded_edge'] is None
  assert p['model']=='stage643:development-model:anim:en:japanese-clipping:anime'
  assert db.execute('SELECT 1 FROM model WHERE id=?',(p['model'],)).fetchone() is None
  for old_table, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%development_model_registry'"):
   assert old_table.isidentifier()
   assert db.execute(f'SELECT 1 FROM {old_table} WHERE id=?',(p['model'],)).fetchone() is None
  for table,key,digest in p['locks']:
   assert table in {'model','membership'} and h(get(db,table,key))==digest
  for ix,src,hh,mm,st in p['other_slots']:
   ov,mod,status=exact[ix]
   assert j['slots'][ix]['source']==src and ((h(ov) if ov else None),mod,status)==(hh,mm,st)
  assert all(q[0].startswith('https://') for q in p['sources'])
  out.append(dict(p,disposition='documented_development_formation_separate_admission',
    proposed_model=p['model'],raw_glosses=a['glosses'],prior_documentary_overlay=json.loads(prior) if prior else None,
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=False,old_rank_comparator_preserved=True)))
 assert {(*r['source'][1:3],r['view_slot']) for r in out}==EXPECTED and len(out)==2
 return out
def run(base,out):
 assert sha(base) in {PHYSICAL,'3039cdb2e09f9c6a6710046683bfa3e36ca08105b3faed034ca8ca3d7c24834f'},'unverified D372N parent'
 q=counts(base,OLD); assert q=={'en':50,'de':11}
 out.mkdir()
 idx=out/'D373N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  rows=make_packet(db)
  created={r['proposed_model'] for r in rows}
  assert len(created)==1
  dev=dict(language='en',family='et11:family:anim',root='anim',canonical_id=None,frequency=None,representative=None,
    first_formative='Japanese lexical clipping of animēshon, not a retained complete English -ation suffix',
    route=['English animation','Japanese アニメーション','Japanese アニメ','English anime'],
    boundary='Only the attested Japanese-origin and stylistic English senses are included; not an answer to canonical admission or the global generic sense.',
    contrast_model='stage643:model:anim:en:-ation:process',source_slots=[r['source'] for r in rows])
  db.execute(f'CREATE TABLE {CAT}(id TEXT PRIMARY KEY NOT NULL,payload TEXT NOT NULL) WITHOUT ROWID')
  db.execute(f'INSERT INTO {CAT} VALUES (?,?)',(next(iter(created)),J(dev)))
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,development_model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  for row in rows:
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),row['view_slot'],row['proposed_model'],J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   WITH prior AS MATERIALIZED (SELECT * FROM {OLD})
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          COALESCE(p.development_model,c.exact_whole_slot_model) AS exact_whole_slot_model,
          CASE WHEN p.development_model IS NOT NULL THEN 'development_documented_formation_admission_pending' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
   FROM prior c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  cid=rows[0]['census_id']; assert all(r['census_id']==cid for r in rows)
  new_local=bounded_view(db,V,cid); old_local=bounded_view(db,OLD,cid)
  for row in rows:
   assert new_local[row['view_slot']]==(J(row),row['proposed_model'],'development_documented_formation_admission_pending')
  assert db.execute(f"""WITH n AS MATERIALIZED (SELECT * FROM {V}), p AS MATERIALIZED (SELECT * FROM {OLD}) SELECT count(*) FROM n JOIN p USING(census_id,source_slot)
     WHERE n.exact_whole_slot_model IS NOT p.exact_whole_slot_model
        OR n.exact_whole_slot_status IS NOT p.exact_whole_slot_status
        OR n.development_overlay IS NOT p.development_overlay""").fetchone()==(2,)
  for row in rows:
   for ix,*_ in row['other_slots']:
    assert new_local[ix]==old_local[ix]
  logic=logical_hash(db,{NEW,CAT})
 after=counts(tmp,V);assert after=={'en':48,'de':11}
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=2,resolved_whole_scopes=2,open_by_language=after,
    changed_tables={NEW:2,CAT:1},development_models_added=sorted(created),new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
