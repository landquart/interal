"""Close the verified AG Interaktion roster, not the catalogue or an IPM sense."""
import argparse,json,os,shutil,sqlite3,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='2fa043e07b6e18132f9135b428a54e1ca0627a83f458aee94fb559b5dd7c765e'
SOURCE_PROOF='89a766adee8ab7a26b38c55b607de9877fee5635d00e9bf3b61a13fae2500bc3'
ROSTER_PROOF='b3d9844811bbbe9b39a863d29cdcde71370616e78a2b9a8642f4e8a95c00fba8'
MODEL='stage643:model:ag:de:prefix:between:inter:postroot:action:tion'
S='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
I='et11:lexeme:1579';M='et11:membership:1579'
LEDGER='stage643_exact_ag_interaktion_roster_d236'
POOL='stage643_current_recorded_pool'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
OLD='coverage_recheck_required'
SOURCE_LEDGER='stage643_ipm_national_native_bounds_d235'
T0={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,SOURCE_LEDGER,'model'}
def read(db,table,where,args,k='payload'):
 r=db.execute(f'SELECT {k} FROM {table} WHERE {where}',args).fetchall();need(len(r)==1,'unique key '+table)
 return json.loads(r[0][0])
def run(a):
 par=json.loads(a.parent.read_text())
 need(par['physical_sha256']==sha(a.base) and par['logical_sha256']==PARENT,'D235 checkpoint integrity')
 need(sha(a.source)==SOURCE_PROOF and sha(a.roster)==ROSTER_PROOF,'proof locks')
 need(subprocess.check_output([sys.executable,str(H/'recorded_roster.py'),str(a.base)])==a.roster.read_bytes(),'independent exact roster replay')
 src=json.loads(a.source.read_text()); rs=json.loads(a.roster.read_text())
 need(len(rs)==2 and {r['rank_table'] for r in rs}==set(RANKS) and src['scope']==M and src['source']==S and src['model']==MODEL and not src['sense_IPM_certified'],'exact scope')
 a.out.mkdir(parents=True,exist_ok=False)
 out=a.out/'D236.sqlite'
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on')
   db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'D235 logical identity')
   lo,hi,p=db.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(I,S)).fetchone()
   need([lo,hi]==src['IPM'] and hi>lo>0 and p is None,'positive typed lexical interval; no point')
   d=read(db,SOURCE_LEDGER,'lexeme_id=? AND source_id=?',(I,S))
   need(d['proof']==src and d['new']==[lo,hi,None],'published same exact source proof')
   for t,k in [('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')]:
    p=read(db,t,k+'=?',(I,));need(p['IPM'][S]==[lo,hi] and not p['typed_frequency'] and not p.get('conflicts'),'scope frequency flag')
    p['typed_frequency']=True
    need(db.execute(f'UPDATE {t} SET payload=? WHERE {k}=?',(J(p),I)).rowcount==1,'one row '+t)
   need(db.execute('UPDATE binding SET typed_frequency=1 WHERE membership_id=? AND model_id=? AND typed_frequency=0',(M,MODEL)).rowcount==1,'exact binding flag')
   p=read(db,'model','id=?',(MODEL,));x,=p['candidates']
   need(x['lexeme']==I and x['scopes']==[M] and not x['exact_lexeme_frequency'] and not p['global_representative_certified'],'model metadata')
   x['exact_lexeme_frequency']=True
   db.execute('UPDATE model SET payload=? WHERE id=?',(J(p),MODEL))
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for z in rs:
    t=z['rank_table'];need(z['winner']==I and z['model']==MODEL and not z['typed_gate_currently_passes'],'only exact child')
    r=read(db,t,'model=?',(MODEL,)); q=read(db,POOL,'rank_table=? AND model=?',(t,MODEL))
    e,=q['recorded_competitors'];child,=r['documented_candidates']
    need(child['F']==z['F'] and r['frequency_bounds']==z['F'] and child['lexeme']==I and q['documented_representative']==r['documented_representative']==I and not child['typed_frequency'],'one exact winning anchor')
    need(e==z['rival'] and e[-1]==z['maximum_possible_F']<q['representative_F_lower']==z['F'][0],'strict verified effective cap')
    need(r['current_recorded_pool_status']==q['status']==OLD and not r[STRICT] and not q['strict_recorded_representative'] and all(not k['global_certified'] and not k['coverage_complete'] for k in (q,r)),'recorded-only prior state')
    child['typed_frequency']=True
    r.update({STRICT:I,'current_recorded_pool_status':GOOD,'recorded_pool_proof_table':LEDGER})
    # Preserve the literal comparison in the recorded roster and the historical raw cap.
    q.update(status=GOOD,strict_recorded_representative=I,unbounded_or_overlapping_recorded_competitors=[])
    db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),MODEL))
    db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(q),t,MODEL))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,MODEL,J(dict(checked=z,source_receipt_sha256=SOURCE_PROOF,typed_nonpoint_lexical=True,global_certified=False))))
   db.commit()
   need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   edit={t:1 for t in (*RANKS,'ipm_lexeme','stage643_frequency_replay','binding','model')};edit[POOL]=2
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,w in [('main','orig'),('orig','main')]:
     d=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {w}."{t}"'
     if t in edit:need(db.execute(f'SELECT count(*) FROM ({d})').fetchone()==(edit[t],),'scope drift '+t)
     else:need(db.execute(f'SELECT 1 FROM ({d}) LIMIT 1').fetchone() is None,'unrelated table '+t)
   totals={t:db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
   national={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(all(totals[t]==par['rank_status'][t]['scoped_winner_total']+1 and national[t]==par['scoped_national_winner_totals'][t]+1 for t in RANKS),'exact new representative count')
   logic=logical_hash(db,set(edit)|{LEDGER})
  os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=totals,scoped_national_winner_totals=national,new_scoped_models=1,
   model=MODEL,representative=I,source_bound=[lo,hi],production_changed=False,global_certified=False,complete=False,
   membership_changes=0,source_interval_changes=0,lexical_points_added=0,sense_points_added=0,integrity_check='ok',foreign_key_check='ok',changes=edit)
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','source','roster','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
