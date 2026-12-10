"""Atomically apply development-only formation proof overlays. No admission or rank edits."""
import argparse,hashlib,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='b4aed684339a6c9ee447eae1d69ee1afaa8e303c1519c87851152be66d97cb48'
T0={*RANKS,'stage643_current_recorded_pool','stage643_exact_national_recorded_rosters_d283','stage643_national_history_evidence'}
LEGACY='stage643_v181_reconciled_census'
TABLE='stage643_v284_national_formation_scope_overlay'
VIEW='stage643_v284_effective_scope_formation'
allowed={('Aktivator\tnoun',3),('Mirakelfrucht\tnoun',0),('Industriestaat\tnoun',0),('Kleinstaat\tnoun',0),('Nachtwächterstaat\tnoun',0)}
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==load(a.lock)['sha256'],'exact parent/packet pins')
 rows=proof['scope_overlays']
 need(len(rows)==len(allowed) and {(r['reference'],r['source'][2]) for r in rows}==allowed and proof['not_admission'] and proof['old_version_frozen'],'exact development scope set')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'base logical state')
   db.execute(f'CREATE TABLE {TABLE}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {LEGACY}(id)) WITHOUT ROWID')
   for r in rows:
    cid=r['census_id']; slot=r['source'][2]
    s,=db.execute(f'SELECT payload FROM {LEGACY} WHERE id=?',(cid,)).fetchone()
    j=json.loads(s)['slots'][slot]
    need(H(s)==r['census_sha256'] and j['source']==r['source'] and j['status']=='undecided' and not j['holds'] and not j.get('model') and j['glosses']==r['raw_glosses'],'exact unadmitted unprotected source slot')
    need(r['development_only'] and r['other_slots_unchanged'] and not any(r[k] for k in ('membership_admitted','frequency_changed','rank_changed','whole_head_formation_claimed')),'record-only scope')
    for lockrow in r['locks']:
     table,sql,args,h=lockrow
     z,=db.execute(f'SELECT payload FROM {table} WHERE {sql}',args).fetchone()
     need(H(z)==h,'exact source/parent locks')
    source_scope=':'.join(str(x) for x in r['source'][:4])
    db.execute(f'INSERT INTO {TABLE} VALUES (?,?,?,?)',(cid,source_scope,slot,J(r)))
   db.execute(f"""CREATE VIEW {VIEW} AS
     SELECT c.id AS census_id, CAST(j.key AS INTEGER) AS source_slot,
       json_extract(c.payload,'$.reference') AS reference, j.value AS original_slot,
       p.payload AS development_overlay,
       CASE WHEN json_extract(p.payload,'$.disposition')='exact_formation_documented_admission_separate'
            THEN json_extract(p.payload,'$.proposed_model') ELSE json_extract(j.value,'$.model') END AS exact_whole_slot_model,
       CASE WHEN json_extract(p.payload,'$.disposition')='exact_formation_documented_admission_separate'
            THEN 'documented_formation_admission_separate' ELSE json_extract(j.value,'$.status') END AS exact_whole_slot_status
     FROM {LEGACY} c JOIN json_each(c.payload,'$.slots') j
     LEFT JOIN {TABLE} p ON p.census_id=c.id AND p.source_slot=CAST(j.key AS INTEGER)
   """)
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     need(db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
   need(db.execute(f'SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL').fetchone()==(len(allowed),),'effective scope entries')
   need(db.execute(f"SELECT source_slot,exact_whole_slot_status,exact_whole_slot_model FROM {VIEW} WHERE reference='Aktivator'||char(9)||'noun' ORDER BY source_slot").fetchall()==[(0,'prior_exact_scope_hold',None),(1,'undecided',None),(2,'undecided',None),(3,'documented_formation_admission_separate','stage643:model:ag:de:iv')],'separate exact live readings')
   logic=logical_hash(db,{TABLE})
  out=a.out/'D284.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
   changed_tables={TABLE:len(rows)},new_views=[VIEW],rank_changes=0,formation_evidence_applied=len(rows),whole_exact_formation_scopes=1,bounded_scope_only=4,
   parent_logical_sha256=PARENT,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,
   membership_changes=0,source_interval_changes=0,integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
