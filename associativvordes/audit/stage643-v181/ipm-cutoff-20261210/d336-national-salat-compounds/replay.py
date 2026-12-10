"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='86540f60453f10a916b8de0d12aa6e06345b3e65bc2ca357e5d89ccd537f5737'
PHYSICAL='6f1c589c8db73115086cb0dbeb34cb20aa74b60ce067d4b2d2ad419b85a158cc'
K='stage643_v181_reconciled_census'
OLD='stage643_v335_effective_scope_formation'
OLDTAB='stage643_v335_national_formation_scope_overlay'
NEW='stage643_v336_national_formation_scope_overlay'
V='stage643_v336_effective_scope_formation'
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
MID='stage643:model:sal:de:prefix:direction:in'
PREVCAT='stage643_v335_development_model_registry'
ANCHOR='et11:membership:10133'
DISH='s642:membership:c884df8a56fb2801f74d86867027e57f5c5446837766603c1258d5759b9bf239'
ANCHOR_SHA='810709bfdc13d82877300f6021a4b5d43fa2bfb7902b56eab02a42b604c798a3'
DISH_SHA='e5fc79089b111c52f17645e5bacc95dc60af96f82e64c4d04ef00b49a1b8d077'
MODEL_SHA='2375411bbc74b7666548a92488f4578678659e3552306fa96e3f231f9a99e463'
BAR='a8eb433d5bc52b6ff1b53536a3975c72211c2a42fb2895aeb64ab53035d2d71f'
TARGETS={(123789,0),(230142,0),(1216365,0),(345227,0),(345227,1),(243255,0)}
def make_packet(db):
 out=[]
 assert h(get(db,'model',MID))==MODEL_SHA
 assert h(get(db,'membership',ANCHOR))==ANCHOR_SHA
 assert h(get(db,'membership',DISH))==DISH_SHA
 assert json.loads(get(db,'membership',DISH))['source']['published_binding']['parent_membership_id']==ANCHOR
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];raw=get(db,K,cid); j=json.loads(raw)
  slot=p['view_slot']; a=j['slots'][slot]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source']==p['source'] and not a['holds']
  assert j['family']=='et11:family:sal' and j['language']=='de'
  assert tuple(a['source'][1:3]) in TARGETS
  assert by_view(db,OLD,cid,slot)==(None,None,'undecided')
  assert all(q[0].startswith('https://') for q in p['sources'])
  out.append(dict(p,disposition='exact_formation_documented_admission_separate',
    proposed_model=MID,raw_glosses=a['glosses'],
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=False,old_rank_comparator_preserved=True,model_sha256=MODEL_SHA,archived_anchor=[ANCHOR,ANCHOR_SHA],culinary_compound_control=[DISH,DISH_SHA],earlier_italian_donor_variants_preserved=True)))
 assert {tuple(r['source'][1:3]) for r in out}==TARGETS and len(out)==6
 return out
def run(base,out):
 assert sha(base)==PHYSICAL,'unverified D335N parent'
 q=counts(base,OLD); assert q=={'en':91,'de':33}
 out.mkdir()
 idx=out/'D336N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB,PREVCAT})==PARENT
  rows=make_packet(db)
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,development_model TEXT REFERENCES model(id),payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  for row in rows:
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),row['view_slot'],row['proposed_model'],J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          COALESCE(p.development_model,c.exact_whole_slot_model) AS exact_whole_slot_model,
          CASE WHEN p.development_model IS NOT NULL THEN 'documented_formation_admission_separate' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
   FROM {OLD} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  for row in rows:
   assert by_view(db,V,row['census_id'],row['view_slot'])==(J(row),row['proposed_model'],'documented_formation_admission_separate')
  assert db.execute(f'SELECT count(*) FROM {V} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(331,)
  logic=logical_hash(db,{NEW})
 after=counts(tmp,V);assert after=={'en':91,'de':27}
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=6,resolved_whole_scopes=6,open_by_language=after,
    changed_tables={NEW:6},models_reused=[MID],new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
