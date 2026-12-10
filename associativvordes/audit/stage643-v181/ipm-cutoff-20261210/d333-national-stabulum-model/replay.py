"""Resolve independently evidenced formations in an isolated development layer."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='7998a6e9629e000228baf307b22d188d1cc635158ed6746aad4dc6ec2e4f494b'
PHYSICAL='6a6ac354817a91b63de792156d0f8a985fe4d84ad662fc2373cf01cf3e2e2a74'
K='stage643_v181_reconciled_census'
OLD='stage643_v332_effective_scope_formation'
OLDTAB='stage643_v332_national_formation_scope_overlay'
NEW='stage643_v333_national_formation_scope_overlay'
V='stage643_v333_effective_scope_formation'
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
MID='stage643:development-model:st:en:latin-pivot:stabulum'
CAT='stage643_v333_development_model_registry'
STABLE=('13b8654850c7814b0bd598ac58a0126219e292a31f3bfb742658ec572f0e1a77',0)
ORG=('446623870ae081fd099d12a4b06ff5e0dff1d7c747978fded07f4668abe2266b',1)
RAIL=('51cf12b015fc66c6aceca1ec04d5c4870a794442dc55072e500f0af08386be89',0)
def make_packet(db):
 out=[]
 for p in json.loads((CURRENT/'loci.json').read_text(encoding='utf-8')):
  cid=p['census_id'];raw=get(db,K,cid); j=json.loads(raw)
  slot=p['view_slot']; a=j['slots'][slot]
  assert h(raw)==p['census_sha256'] and j['reference']==p['reference']
  assert a['source']==p['source'] and not a['holds']
  assert by_view(db,OLD,cid,slot)==(None,None,'undecided')
  model=p['contrast_model']
  assert h(get(db,'model',model))==p['model_sha256']
  assert all(q[0].startswith('https://') for q in p['sources'])
  if p['whole']:
   assert j['family']=='et11:family:st' and j['language']=='en'
   assert model=='stage643:model:st:en:latin-pivot:stabilis'
  else:
   assert a['source'][1:3]==[104903,1]
   assert by_view(db,OLD,cid,0)[1:]==(model,D)
  out.append(dict(p,disposition='documented_development_formation_separate_admission' if p['whole'] else 'documented_formative_contrast_whole_scope_open',
    proposed_model=MID if p['whole'] else None,raw_glosses=a['glosses'],membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True,
    proof=dict(whole_scope_open=not p['whole'],old_rank_comparator_preserved=True)))
 assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})==6
 assert sum(r['whole'] for r in out)==5
 assert {r['source'][1] for r in out if r['whole']}=={307646,625252,574818,578411,129947}
 return out
def run(base,out):
 assert sha(base)==PHYSICAL,'unverified D332N parent'
 q=counts(base,OLD); assert q=={'en':103,'de':33}
 out.mkdir()
 idx=out/'D333N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  rows=make_packet(db)
  assert not db.execute("SELECT id FROM model WHERE language='en' AND family='et11:family:st' AND id LIKE '%stabulum%'").fetchone()
  db.execute(f'CREATE TABLE {CAT}(id TEXT PRIMARY KEY,payload TEXT NOT NULL) WITHOUT ROWID')
  candidate=dict(id=MID,family='et11:family:st',language='en',first_formative='-bulum',root='sta-',pivot='stabulum',type='latin-pivot',
    learned_formation=False, development_only=True,canonical_id=None,admitted_memberships=0,comparison_pool_complete=False,
    representative=None,frequency=None,global_representative_certified=False,
    evidence=[
      ['https://dcc.dickinson.edu/grammar/latin/derivation-nouns','Allen and Greenough §240: sta-bulum, deverbal instrumental/local nominal suffix'],
      ['https://upload.wikimedia.org/wikipedia/commons/3/32/Grammar_of_the_Latin_language%3B_%28IA_grammeroflatinla00schm%29.pdf#page=170','Schmitz original grammar p164: stabulum from sto, stare'],
      ['https://www.anglo-norman.net/entry/stable_1','Anglo-Norman project documents the horse building noun; FEW 12,222a stabulum'],
      ['https://www.anglo-norman.net/entry/estable_1','Anglo-Norman side form, same donor and matching noun scope']],
    known_open_scopes=[STABLE,ORG,RAIL],
    source_scope_ids=[r['source'][:4] for r in rows if r['whole']],
    admission_constraints='Development-only typed formation; no canonical/model rank/frequency publication. Previously confirmed stabilis entries remain untouched.')
  db.execute(f'INSERT INTO {CAT} VALUES (?,?)',(MID,J(candidate)))
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,development_model TEXT REFERENCES {CAT}(id),payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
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
   assert by_view(db,V,row['census_id'],row['view_slot'])==(J(row),row['proposed_model'],'development_documented_formation_admission_pending' if row['whole'] else 'undecided')
  for cid,k in (STABLE,ORG,RAIL):assert by_view(db,V,cid,k)==by_view(db,OLD,cid,k)
  assert db.execute(f'SELECT count(*) FROM {V} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(318,)
  logic=logical_hash(db,{NEW,CAT})
 after=counts(tmp,V);assert after=={'en':98,'de':33}
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=6,resolved_whole_scopes=5,open_by_language=after,
    changed_tables={NEW:6,CAT:1},development_models=[candidate],new_views=[V],integrity_check='ok',foreign_key_check='ok',
    scoped_overlays=rows)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
