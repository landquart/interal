"""Atomically apply development-only formation proof overlays. No admission or rank edits."""
import argparse,hashlib,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='4afc8706f6642491586c7d76d19f67814cd28396f935b6220b261604e90d118d'
TABLE='stage643_national_history_evidence'
T0={'stage643_v297_national_formation_scope_overlay','stage643_v297_prior_recorded_rank_impact'}
OLDVIEW='stage643_v297_effective_scope_formation'
VIEW='stage643_v298_effective_scope_formation'
NEW='stage643_v298_national_formation_scope_overlay'
IMPACT='stage643_v298_rechecked_stabilis_impact'
LEGACY='stage643_v181_reconciled_census'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==load(a.lock)['sha256'],'exact parent/packet pins')
 formation=proof['scope_overlays']
 positives=sum(r['disposition']=='exact_formation_documented_admission_separate' for r in formation)
 unrelated=sum(r['disposition']=='documented_different_branch_from_target_family' for r in formation)
 need(positives==proof['exact_count'] and unrelated==0,'independent affirmative and negative source scopes')
 need(len(formation)==proof['exact_count'] and len(formation)==len({(r['census_id'],r['view_slot']) for r in formation}),'nonduplicate exact development formation set')
 need(not proof['canonical_changes'],'development-only evidence')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'base logical state')
   db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {LEGACY}(id)) WITHOUT ROWID')
   for r in formation:
    cid=r['census_id']; slot=r['view_slot']
    base,=db.execute(f'SELECT payload FROM {LEGACY} WHERE id=?',(cid,)).fetchone()
    j=json.loads(base)['slots'][slot]
    need(H(base)==r['census_sha256'] and j['source']==r['source'] and j['status']=='undecided' and not j['holds'] and not j.get('model') and j['glosses']==r['raw_glosses'],'exact unadmitted unprotected source slot')
    need(r['development_only'] and r['other_slots_unchanged'] and not any(r[k] for k in ('membership_admitted','frequency_changed','rank_changed','whole_head_formation_claimed')),'record-only scope')
    for lockrow in r['locks']:
     table,sql,args,h=lockrow
     z,=db.execute(f'SELECT payload FROM {table} WHERE {sql}',args).fetchone()
     need(H(z)==h,'exact source/parent locks')
    old=db.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {OLDVIEW} WHERE census_id=? AND source_slot=?',(cid,slot)).fetchall()
    need(old==[(None,None)],'do not override or double count earlier documentary scope')
    if r['disposition']=='documented_different_branch_from_target_family':
     need(r['proposed_model'] is None and r['proof']['old_comparators_untouched'] and r['proof']['no_bare_ref_pruning'] and bool(r['proof']['analysis']),'no whole-head pruning or false model')
    else:
     need(r['disposition']=='exact_formation_documented_admission_separate' and bool(r['proposed_model']),'affirmative source-scoped model')
    source_scope=':'.join(str(x) for x in r['source'][:4])
    db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?)',(cid,source_scope,slot,J(r)))
   db.execute(f"""CREATE VIEW {VIEW} AS
     SELECT c.census_id, c.source_slot, c.reference, c.original_slot,
       coalesce(p.payload,c.development_overlay) AS development_overlay,
       CASE WHEN json_extract(p.payload,'$.disposition')='exact_formation_documented_admission_separate' THEN json_extract(p.payload,'$.proposed_model') ELSE c.exact_whole_slot_model END AS exact_whole_slot_model,
       CASE WHEN json_extract(p.payload,'$.disposition')='exact_formation_documented_admission_separate' THEN 'documented_formation_admission_separate' WHEN json_extract(p.payload,'$.disposition')='documented_different_branch_from_target_family' THEN 'documented_different_branch_from_target_family' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
     FROM {OLDVIEW} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot
   """)
   db.execute(f'CREATE TABLE {IMPACT}(census_id TEXT NOT NULL,source_slot INT NOT NULL,rank_table TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_slot,rank_table),FOREIGN KEY(census_id) REFERENCES {LEGACY}(id)) WITHOUT ROWID')
   impact=proof['recorded_rank_impact']
   need(not impact['complete'] and impact['proof_is_recorded_pool_only'] and len(impact['records'])==6,'separate bounded impact checks')
   for r in impact['records']:
    cid,slot,rt,md=(r[k] for k in ('census_id','source_slot','rank_table','model'))
    need(rt in RANKS and not r['global_certified'] and not r['top_five_certified'],'recorded only')
    old,=db.execute('SELECT payload FROM stage643_v297_prior_recorded_rank_impact WHERE census_id=? AND source_slot=? AND rank_table=?',(cid,slot,rt)).fetchone()
    previous=json.loads(old)
    need(H(old)==r['previous_impact_sha256'] and previous['disposition']=='tighter_documentary_cap_needed' and previous['model']==md,'join exact held impact from immediate checkpoint')
    pool,=db.execute('SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?',(rt,md)).fetchone()
    rank,=db.execute(f'SELECT payload FROM {rt} WHERE model=?',(md,)).fetchone()
    need(H(pool)==r['recorded_pool_sha256'] and H(rank)==r['rank_sha256'],'lock exact pool and rank')
    need(r['verified_F_upper']<previous['incumbent_floor'],'strict archived scope only')
    db.execute(f'INSERT INTO {IMPACT} VALUES (?,?,?,?)',(cid,slot,rt,J(r)))
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unrelated data drift '+t)
   need(db.execute(f'SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(161+sum(x['disposition']=='exact_formation_documented_admission_separate' for x in formation),),'effective documented scope count')
   logic=logical_hash(db,{NEW,IMPACT})
  out=a.out/'D298.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
   changed_tables={NEW:len(formation),IMPACT:len(impact['records'])},impact_scope_counts=impact['scope_counts'],new_views=[VIEW],rank_changes=0,formation_proofs_applied=positives,different_branch_scope_count=unrelated,
   parent_logical_sha256=PARENT,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,
   membership_changes=0,source_interval_changes=0,integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
