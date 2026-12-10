"""Apply only source-specific incomplete formation evidence without changing any old table, rank or membership."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='78b09893b32ff3c3468b75f0846868e96379f01394d802804d826ad00cf2fc19'
PHYSICAL='7d2f38b8f100acb9753d5be66cf2b8509e6f229624e696e9deebb017eed221a0'
K='stage643_v181_reconciled_census'
OLD='stage643_v330_effective_scope_formation'
OLDTAB='stage643_v330_national_formation_scope_overlay'
NEW='stage643_v331_national_formation_scope_overlay'
V='stage643_v331_effective_scope_formation'
D='documented_formation_admission_separate'
RULE='bounded_formation_subreading_only'
RUP='stage643:model:rup:en:latin-pivot:interruptio'
RIVAL='stage643:model:rup:en:prefix:between:inter'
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
def make_packet(db):
 out=[]
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];raw=get(db,K,cid); j=json.loads(raw); a=j['slots'][0]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source'][1:3]==[p['raw_id'],0] and not a['holds']
  assert by_view(db,OLD,cid,0)==(None,None,'undecided')
  model=p['proposed_model'] or p['contrast_model']
  assert h(get(db,'model',model))==p['model_sha256']
  assert all(s[0].startswith('https://') for s in p['sources'])
  if p['raw_id']==81514:
   noun='5f4fad42fe69d9ae782d335792756846d0afff6cf0ece8accd4867a30d3486e1'
   assert h(get(db,K,noun))=='b6d7a00f7f582a1b933995468829590e8c3d0e7329d2892e2907ff15f3d937cc'
   assert all(by_view(db,OLD,noun,x)[1:]==(model,D) for x in (0,1))
   assert p['disposition']==RULE
  else:
   assert p['proposed_model'] is None
  if p['raw_id']==61481:
   assert not db.execute("select 1 from model where language='en' and family='et11:family:pan' and (id like '%compagna%' or id like '%companatic%')").fetchone()
  out.append(dict(p,view_slot=0,source=a['source'],raw_glosses=a['glosses'],
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=True,old_rank_comparator_preserved=True)))
 assert len(out)==len({r['census_id'] for r in out})==4
 return out
def run(base,out):
 assert sha(base)==PHYSICAL,'unverified D330N parent'
 q=counts(base,OLD); assert q=={'en':103,'de':33}
 out.mkdir()
 idx=out/'D331N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  rows=make_packet(db)
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  for row in rows:
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),0,J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          c.exact_whole_slot_model,c.exact_whole_slot_status
   FROM {OLD} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  for row in rows:
   assert by_view(db,V,row['census_id'],0)==(J(row),None,'undecided')
  assert db.execute(f'SELECT count(*) FROM {V} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(313,)
  logic=logical_hash(db,{NEW})
 after=counts(tmp,V);assert q==after
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=4,resolved_whole_scopes=0,open_by_language=after,
    changed_tables={NEW:4},new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
