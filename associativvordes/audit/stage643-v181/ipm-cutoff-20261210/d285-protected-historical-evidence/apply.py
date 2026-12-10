"""Atomically apply development-only formation proof overlays. No admission or rank edits."""
import argparse,hashlib,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='d9ca45033e83df3f4f3d26b5f2620f5a6c3f446c276aead19cbafe091ac2d882'
TABLE='stage643_national_history_evidence'
T0={'stage643_v284_national_formation_scope_overlay'}
OLDVIEW='stage643_v284_effective_scope_formation'
VIEW='stage643_v285_effective_scope_formation'
NEW='stage643_v285_national_formation_scope_overlay'
LEGACY='stage643_v181_reconciled_census'
SCOPE_SET={('Präteritumperfekt\tnoun',0),('Superperfekt\tnoun',0),('Einschreibung\tnoun',0),('Einschreibung\tnoun',1),('consonantly\tadv',0),('inconsonant\tadj',0)}
IDS={'et11:membership:3655','s642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935'}
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==load(a.lock)['sha256'],'exact parent/packet pins')
 rows=proof['historical_evidence']; formation=proof['scope_overlays']
 need(len(formation)==len(SCOPE_SET) and {(i['reference'],i['source'][2]) for i in formation}==SCOPE_SET,'exact development formation set')
 need(len(rows)==len(IDS) and {r['id'] for r in rows}==IDS and not proof['canonical_changes'],'exact protected history set')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'base logical state')
   for r in rows:
    k=r['id']
    need(r['protected_unchanged'] and not r['admission_or_binding_change'] and not r['decisive_for_all_alternatives'],'protected history only')
    for t,col,sha_name in [('stage643_national_residual_reconciliation','id','parent_reconciliation_SHA'),('direct_model_review','scope','direct_review_SHA'),('residual','id','residual_SHA')]:
     s,=db.execute(f'SELECT payload FROM {t} WHERE {col}=?',(k,)).fetchone()
     need(H(s)==r[sha_name],'protected exact scope hash')
    need(not db.execute('SELECT 1 FROM binding WHERE membership_id=?',(k,)).fetchone(),'not equivalent to an admitted binding')
    db.execute(f'INSERT INTO {TABLE} VALUES (?,?)',(k,J(r)))
   db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {LEGACY}(id)) WITHOUT ROWID')
   for r in formation:
    cid=r['census_id']; slot=r['source'][2]
    base,=db.execute(f'SELECT payload FROM {LEGACY} WHERE id=?',(cid,)).fetchone()
    j=json.loads(base)['slots'][slot]
    need(H(base)==r['census_sha256'] and j['source']==r['source'] and j['status']=='undecided' and not j['holds'] and not j.get('model') and j['glosses']==r['raw_glosses'],'exact unadmitted unprotected source slot')
    need(r['development_only'] and r['other_slots_unchanged'] and not any(r[k] for k in ('membership_admitted','frequency_changed','rank_changed','whole_head_formation_claimed')),'record-only scope')
    for lockrow in r['locks']:
     table,sql,args,h=lockrow
     z,=db.execute(f'SELECT payload FROM {table} WHERE {sql}',args).fetchone()
     need(H(z)==h,'exact source/parent locks')
    source_scope=':'.join(str(x) for x in r['source'][:4])
    db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?)',(cid,source_scope,slot,J(r)))
   db.execute(f"""CREATE VIEW {VIEW} AS
     SELECT c.census_id, c.source_slot, c.reference, c.original_slot,
       coalesce(p.payload,c.development_overlay) AS development_overlay,
       coalesce(json_extract(p.payload,'$.proposed_model'),c.exact_whole_slot_model) AS exact_whole_slot_model,
       CASE WHEN p.payload IS NOT NULL THEN 'documented_formation_admission_separate' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
     FROM {OLDVIEW} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot
   """)
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if t==TABLE:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchone()==(len(IDS) if u=='main' else 0,),'history additions only')
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unrelated data drift '+t)
   need(db.execute(f'SELECT count(*) FROM {VIEW} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(len(formation)+1,),'effective documented scope count')
   logic=logical_hash(db,{TABLE,NEW})
  out=a.out/'D285.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
   changed_tables={TABLE:len(rows),NEW:len(formation)},new_views=[VIEW],rank_changes=0,protected_history_receipts=len(rows),formation_proofs_applied=len(formation),
   parent_logical_sha256=PARENT,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,
   membership_changes=0,source_interval_changes=0,integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
