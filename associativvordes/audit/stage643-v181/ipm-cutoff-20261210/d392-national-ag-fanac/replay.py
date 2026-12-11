"""Reproduce the exact AG fanac root-clipping determination without changing the index."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
from apply_bounds import J,logical_hash,sha
ROOT=Path(__file__).parent
K='stage643_v181_reconciled_census'
OLD='stage643_v391_effective_scope_formation'
OLDTAB='stage643_v391_national_formation_scope_overlay'
NEW='stage643_v392_national_formation_scope_overlay'
VIEW='stage643_v392_effective_scope_formation'
CID='7b8606d182f4551eefd7cdd680e0b1edf30ba15991411a25040408ece7f20ab1'
CENSUS='0e234c80194e8e6f147fe0d0cc6dcd3155e8ad92a130e89d48c157388696d4b9'
BASE_LOG='7c7022b6807ed2f139450de194d35aed8b889ea5f3f4e352b07ad9c630541e78'
BASE_BIN={'0b73ad6c1ab0c6358b70ad0d3c4525051002af4e1ceb3f80ddd59f0c4c0b4962','049de6c57a6bba51e69118f7f90198ec1313cbc647896906e9e049ba76b4f6e8'}
DISP='documented_deformed_root_from_target_family'
REF='fanac\tnoun'
MODEL='stage643:model:ag:en:latin-pivot:activus'
def dig(s):return hashlib.sha256(s.encode()).hexdigest()
def count(db,view):
 return json.loads(subprocess.check_output([sys.executable,str(ROOT/'census.py'),str(db),view]))['exact_unresolved_scope_counts']
def get(d,t,k):
 return d.execute(f'SELECT payload FROM {t} WHERE id=?',(k,)).fetchone()[0]
def run(base,out):
 assert sha(base) in BASE_BIN and count(base,OLD)=={'en':32,'de':7}
 out.mkdir()
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as c:
  c.execute('PRAGMA foreign_keys=ON')
  c.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(c,{OLDTAB})==BASE_LOG
  original=get(c,K,CID)
  assert dig(original)==CENSUS
  scope=json.loads(original)
  a,=scope['slots']
  assert (scope['reference'],scope['family'],scope['language'])==(REF,'et11:family:ag','en')
  assert a['source'][1:3]==[527868,0] and not a['holds']
  assert a['glosses']==['The activity of fans, particularly of science fiction.']
  assert a['conditional_formation']['anchors'][0]['word']=='activity'
  assert a['conditional_formation']['model']==MODEL
  assert dig(get(c,'membership','et11:membership:1545'))=='1a0837c3e6dd567dc3b328d20d01a98b01dfa20fceded03b25d3717295e72784'
  exact=c.execute(f'WITH b AS MATERIALIZED(SELECT * FROM {OLD}) SELECT development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM b WHERE census_id=? AND source_slot=0',(CID,)).fetchone()
  assert exact==(None,None,'undecided')
  rk={}
  for table in ('stage643_model_rank','stage643_working_rank'):
   raw=c.execute(f'SELECT payload FROM {table} WHERE model=?',(MODEL,)).fetchone()[0]
   p=json.loads(raw);lo=p['frequency_bounds'][0];hi=dict(p['open_external_competitors'])[REF]
   assert (hi,lo)==(66.66666666666667,84.81979995856724) and hi<lo
   rk[table]=dict(cap=hi,floor=lo,payload_sha256=dig(raw))
  roster=sorted(json.loads(p)['word'] for (p,) in c.execute("SELECT payload FROM membership WHERE family='et11:family:ag' AND language='en'"))
  assert len(roster)==24 and 'activity' in roster and 'fanac' not in roster
  assert all(('act' in w or 'ag' in w) for w in roster)
  sources=json.loads((ROOT/'sources.json').read_text())
  assert len(sources)>=3 and all(s[0].startswith('https://') for s in sources)
  proof=dict(disposition=DISP,census_id=CID,census_sha256=CENSUS,source=a['source'],view_slot=0,exact_gloss=a['glosses'],family=scope['family'],reference=REF,sources=sources,analysis='Fan jargon explicitly contracts fan activity: fan + ac(tivity). The English activity anchor has act-, not ac-. The shortened spelling cuts final t from the operative root, before the documented -iv formative. An etymological link alone does not make the clipped root intact. Neither frequency dominance nor this rejection supplies an exclusion for any other head or sense.',recorded_rank_for_context_only=rk,attested_canonical_anchor='et11:membership:1545',canonical_changes=False,index_write=False,rank_changes=False,frequencies_changed=False)
  c.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL REFERENCES {K}(id),source_slot INTEGER NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_slot)) WITHOUT ROWID')
  c.execute(f'INSERT INTO {NEW} VALUES (?,0,?)',(CID,J(proof)))
  c.execute(f"""CREATE VIEW {VIEW} AS WITH prior AS MATERIALIZED (SELECT * FROM {OLD})
  SELECT c.census_id,c.source_slot,c.reference,c.original_slot,COALESCE(p.payload,c.development_overlay) AS development_overlay,
         c.exact_whole_slot_model,CASE WHEN p.payload IS NOT NULL THEN '{DISP}' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
  FROM prior c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  c.commit()
  tables=sorted(x for (x,) in c.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"))
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert c.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone() is None,t
  assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not c.execute('pragma foreign_key_check').fetchall()
  delta=c.execute(f"""WITH n AS MATERIALIZED(SELECT * FROM {VIEW}),o AS MATERIALIZED(SELECT * FROM {OLD})
  SELECT n.census_id,n.source_slot,n.exact_whole_slot_status,n.exact_whole_slot_model FROM n JOIN o USING(census_id,source_slot)
  WHERE n.development_overlay IS NOT o.development_overlay OR n.exact_whole_slot_model IS NOT o.exact_whole_slot_model OR n.exact_whole_slot_status IS NOT o.exact_whole_slot_status""").fetchall()
  assert delta==[(CID,0,DISP,None)]
  logic=logical_hash(c,{NEW})
 after=count(tmp,VIEW);assert after=={'en':31,'de':7}
 dst=out/'D392N.sqlite';os.replace(tmp,dst)
 receipt=dict(parent_logical_sha256=BASE_LOG,logical_sha256=logic,physical_sha256=sha(dst),open_by_language=after,resolved_whole_scopes=1,canonical_membership_changes=0,rank_changes=0,source_interval_changes=0,development_models_added=[],production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok',proof=proof)
 for name in ('integration-receipt.json','parent.json'):(out/name).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
