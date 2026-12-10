"""Publish a development identity alias without altering a single frozen input row."""
import argparse,hashlib,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='f8c29c42088eede87774af50cd7473e068200ffbfa89d34c163abd5c6d210354'
OLD='stage643_v312_national_formation_scope_overlay'
NEW='stage643_v313_development_model_identity_alias'
SOURCE='stage643_v312_effective_scope_formation'
FORM='stage643_v313_effective_scope_formation'
GROUP='stage643_v313_effective_development_models'
BIND='stage643_v313_effective_development_bindings'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==load(a.lock)['sha256'],'exact parent/packet pins')
 need(not any(proof[k] for k in ('canonical_membership_changes','canonical_models_changed','frequency_changed','global_certified','production_changed','rank_rows_recomputed')),'alias-view only')
 r,=proof['aliases'];alias,canonical=r['alias'],r['canonical']
 need(alias=='stage643:model:ver:en:latin-pivot:uerax' and canonical=='stage643:model:ver:en:latin-pivot:verax','exact documented alias only')
 need(r['relation']=='same_proven_root_relative_formative_exact_orthography' and r['proof']['old_model_equal'] and not r['proof']['owner_history_exact_matches'],'corroborated exact first element')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,{OLD})==PARENT,'base logical state')
   for t,sql,args,h in r['locks']:
    p,=db.execute('SELECT payload FROM '+t+' WHERE '+sql,args).fetchone()
    need(H(p)==h,'exact alias row locks')
   db.execute(f'CREATE TABLE {NEW}(alias_model_id TEXT PRIMARY KEY REFERENCES model(id),canonical_model_id TEXT NOT NULL REFERENCES model(id),payload TEXT NOT NULL,CHECK(alias_model_id<>canonical_model_id)) WITHOUT ROWID')
   db.execute(f'INSERT INTO {NEW} VALUES (?,?,?)',(alias,canonical,J(r)))
   db.execute(f'CREATE VIEW {FORM} AS SELECT * FROM {SOURCE}')
   db.execute(f"""CREATE VIEW {GROUP} AS SELECT m.id model_id,m.family,m.language,m.payload FROM model m
    WHERE NOT EXISTS(SELECT 1 FROM {NEW} a WHERE a.alias_model_id=m.id)""")
   db.execute(f"""CREATE VIEW {BIND} AS SELECT b.membership_id,b.model_id original_model_id,COALESCE(a.canonical_model_id,b.model_id) effective_model_id,
   b.F_lower,b.F_upper,b.typed_frequency FROM binding b LEFT JOIN {NEW} a ON a.alias_model_id=b.model_id""")
   need(db.execute(f'SELECT membership_id,original_model_id FROM {BIND} WHERE effective_model_id=? ORDER BY membership_id',(canonical,)).fetchall()==[('et11:membership:12419',canonical),('et11:membership:12420',alias)],'two distinct lexemes in one exact formative group')
   need(db.execute(f'SELECT count(*) FROM {BIND}').fetchone()==db.execute('SELECT count(*) FROM binding').fetchone(),'no membership duplication or loss')
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unrelated data drift '+t)
   logic=logical_hash(db,{NEW})
  out=a.out/'D313.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],changed_tables={NEW:1},
  new_views=[FORM,GROUP,BIND],model_identity_alias_count=1,national_effective_group_totals=proof['national_effective_group_counts'],rank_changes=0,
  parent_logical_sha256=PARENT,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,membership_changes=0,source_interval_changes=0,
  integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
