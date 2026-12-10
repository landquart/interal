"""Install new source evidence in its own exact-slot ledger, no binding promotion."""
from hashlib import sha256
from pathlib import Path
import json,os,shutil,sqlite3,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,logical_hash,RANKS
PARENT='da698f1800d20ea1ba644cade3af1f9cf60ec257f41f54ed99ffeeab02b7b436'
POOL='stage643_current_recorded_pool'
OLD='stage643_cross_archive_native_d201'
CENSUS='stage643_v181_reconciled_census'
LEDGER='stage643_en_exact_mesostate_greek_d202'
P='stage643:model:'
ROSTERS={P+'st:en:latin-pivot:status',P+'st:en:greek-pivot:statikos'}
CENSUS_ID='8c26b122aec95ccb5617f3d254cfdc234117d136824ac9d4134310c57da4700b'
WORKLIST_SHA='b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015'
EXACT={(519863,3)}
def ro(p):
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def patch(db,source,worklist):
 need(len(source)==1 and all(z['id']==CENSUS_ID for z in source)
      and {tuple(z['source'][1:3]) for z in source}==EXACT,'exact residual roster')
 need(sha(worklist)==WORKLIST_SHA,'V181 residual worklist pin')
 wl=[json.loads(line) for line in worklist.read_text().splitlines()]
 need(len(wl)==46,'worklist census')
 open_keys={J(z['scope_key']) for z in wl if not z['counted_as_resolved']}
 for m in sorted(ROSTERS):
  need(db.execute('SELECT language,family FROM model WHERE id=?',(m,)).fetchall()==[('en','et11:family:st')],'live model registry mismatch')
 out=[]
 for p in source:
  id=p['id']; line,slot=p['source'][1:3]
  need(J([p['family'],id,p['source']]) in open_keys and p['reference']=='mesostate'+chr(9)+'noun'
       and p['family']=='et11:family:st','exact active sense or namespace mismatch')
  a=db.execute(f'SELECT payload FROM {CENSUS} WHERE id=?',(id,)).fetchall()
  need(len(a)==1 and sha256(a[0][0].encode()).hexdigest()==p['census_sha256'],'original V181 census changed')
  v=json.loads(a[0][0])
  need((v['language'],v['family'],v['reference'])==('en',p['family'],p['reference']),'source census ref drift')
  s=[z for z in v['slots'] if z['source']==p['source']]
  need(len(s)==1 and s[0]['glosses']==p['glosses'] and s[0]['status']=='undecided'
       and not s[0].get('model'),'scope does not need exact undecided evidence')
  need(p['ruled_out_models']==[P+'st:en:latin-pivot:status']
       and p['model_candidate'] is None,'unapproved extended ST claim')
  need(all(u['status']=='documented_formation_admission_separate' and u['model']==P+'st:en:latin-pivot:status' for u in v['slots'][:2]),'distinct physical readings changed')
  need(all(u['url'].startswith('https://') and u['locator'] for u in p['sources']) and p['sources'],'document pointers')
  out.append({**p,'canonical_binding':None,'scope_remains_open':True,
               'frequency_point_or_transfer':None,'rank_changed':False,'language':'en'})
 return sorted(out,key=lambda a:tuple(a['source'][1:3]))
def run(base,parent,evidence,worklist,out,receipt):
 need(not out.exists() and not receipt.exists(),'unsafe output overwrite')
 par=json.loads(parent.read_text()); oldsha=sha(base)
 need(par['physical_sha256']==oldsha and par['logical_sha256']==PARENT,'parent receipt')
 with ro(base) as db:
  need(logical_hash(db,{*RANKS,POOL,OLD})==PARENT,'parent database logical mismatch')
  rows=patch(db,json.loads(evidence.read_text()),worklist)
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'out.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('PRAGMA foreign_keys=ON')
   db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   db.execute(f'CREATE TABLE {LEDGER}(id TEXT REFERENCES {CENSUS}(id),source_line INT,source_slot INT,payload TEXT NOT NULL,PRIMARY KEY(id,source_line,source_slot)) WITHOUT ROWID')
   db.executemany(f'INSERT INTO {LEDGER} VALUES (?,?,?,?)',[(z['id'],*z['source'][1:3],J(z)) for z in rows])
   db.commit()
   need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite integrity check')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
    for x,y in (('main','orig'),('orig','main')):
     need(not db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone(),'unexpected legacy data change '+t)
   logical=logical_hash(db,{*RANKS,POOL,LEDGER})
  os.replace(v,out)
 need(sha(base)==oldsha,'input modified')
 r=dict(logical_sha256=logical,physical_sha256=sha(out),source_evidence_sha256=sha(evidence),exact_scopes=len(rows),
        scoped_named_routes_disproved=1,exact_definitions_added=1,full_scopes_closed=0,
        previously_open_national_morphology=44,complete=False,global_certified=False,production_changed=False,
        member_or_frequency_writes=0,scoped_winner_totals=par['scoped_winner_totals'],
        scoped_national_winner_totals=par['scoped_national_winner_totals'])
 receipt.write_text(J(r)+'\n');print(J(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
