"""Atomic incremental update of four source intervals; no closure of pool coverage."""
from replay import *
import os,shutil,tempfile
PARENT='9ee99084ba480e8fe8d44d2220902df531bc2e53a582c20b6d8caca12e9082b6'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_en_bnc_envelopes_d226'
PARENT_TABLES={POOL,*RANKS,'binding','ipm_lexeme','ipm_lexeme_source','model','stage643_frequency_replay','stage643_membership_ipm','stage643_exact_de_dlex_lexical_lowers_d225'}
from apply_bounds import logical_hash
REV='d226-en-bnc-locked-preimage-positive-upper'
def payload(c,sql,a):return json.loads(c.execute(sql,a).fetchone()[0])
def run(base,parent,scan,app,proof,out,receipt):
 need(not out.exists() and not receipt.exists(),'do not overwrite existing outputs')
 oldsha=sha(base); par=json.loads(parent.read_text())
 need(par['physical_sha256']==oldsha and par['logical_sha256']==PARENT,'parent receipt lock')
 data=json.loads(proof.read_text())
 with ro(base) as old:
  need(logical_hash(old,PARENT_TABLES)==PARENT,'parent logical lock')
  need(J(compile(old,source(scan,app)))==J(data),'replay differs from source proof')
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('PRAGMA foreign_keys=ON')
   db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   db.execute(f'CREATE TABLE {LEDGER}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
   changes=collections.Counter()
   def update(table,statement,args,number=None):
    n=db.execute(f'UPDATE {table} '+statement,args).rowcount
    need(n==number if number is not None else n>0,'wrong write key: '+table)
    changes[table]+=n
   for x in data['envelopes']:
    i,m,mid=x['lexeme'],x['model'],x['membership']; F=x['F']; cap=x['IPM'][1]
    ev=payload(db,'SELECT evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,SID))
    ev.setdefault('proofs',[]).append({'evidence_id':f'{REV}:{i}:{SID}','source':SID,'IPM':x['IPM'],'prior_IPM':[0.,None],
          'scope':'approved-source interval only, no sense point','source_sha256':APP,'original_sha256':RAW,'stem_pattern':x['stem_pattern'],'proof_sha256':sha(proof)})
    ev.update(IPM=x['IPM'],frequency_revision=REV)
    update('ipm_lexeme_source','SET ipm_upper=?,state=?,evidence=? WHERE lexeme_id=? AND source_id=? AND ipm_upper IS NULL AND lexical_point_ipm IS NULL',(cap,REV,J(ev),i,SID),1)
    update('stage643_membership_ipm','SET ipm_upper=?,state=? WHERE lexeme_id=? AND source_id=? AND ipm_upper IS NULL AND lexical_point_ipm IS NULL',(cap,REV,i,SID))
    for table,key in (('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')):
     p=payload(db,f'SELECT payload FROM {table} WHERE {key}=?',(i,))
     p.update(F=F,source_F=F,IPM=x['all_sources'],categories=x['categories'],
          source_bounds_complete=all(hi is not None for lo,hi in x['all_sources'].values()),frequency_revision=REV)
     if table=='ipm_lexeme':update(table,f'SET F_lower=?,F_upper=?,payload=? WHERE {key}=?',(*F,J(p),i),1)
     else:update(table,f'SET payload=? WHERE {key}=?',(J(p),i),1)
    update('binding','SET F_lower=?,F_upper=? WHERE membership_id=? AND model_id=?',(*F,mid,m),1)
    m0=payload(db,'SELECT payload FROM model WHERE id=?',(m,))
    c0=[z for z in m0['candidates'] if z['lexeme']==i]
    need(len(c0)==1 and m0['working_representative'] is None and not m0['global_representative_certified'],'model observation drift')
    # Preserve the old model payload above as archive: this new named proof is only a current documented-subpool overlay.
    m0['latest_documented_frequency_subpool']=dict(source_revision=REV,lexeme=i,frequency_F=F,
          representative=x['projections'][RANKS[0]]['winner'],coverage_complete=False,global_certified=False)
    update('model','SET payload=? WHERE id=?',(J(m0),m),1)
    for t,p in x['projections'].items():
     r=payload(db,f'SELECT payload FROM {t} WHERE model=?',(m,))
     q=payload(db,f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m))
     for z in r['documented_candidates']:
      if z['lexeme']==i:z['F']=F
     w=p['winner']; status='coverage_recheck_required' if p['coverage_recheck_retained'] else 'recorded_competitor_not_strictly_bounded'
     r.update(documented_representative=w,possible_documented_representatives=[w],
              frequency_bounds=p['documented_model_F'],current_recorded_pool_status=status)
     q.update(documented_representative=w,possible_documented_representatives=[w],representative_F_lower=p['floor'],status=status,unbounded_or_overlapping_recorded_competitors=p['overlapping_recorded_competitors'])
     need(r['new_or_changed_model_competitor_coverage_requires_recheck']==p['coverage_recheck_retained'] and
          r['strict_representative_within_documented_and_recorded_residual_pool'] is None and q['strict_recorded_representative'] is None,
          'cannot promote without coverage')
     update(t,'SET payload=? WHERE model=?',(J(r),m),1)
     update(POOL,'SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m),1)
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(i,SID,J(x)))
   db.commit()
   need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
    for a,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if changes[t]:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(changes[t],)],'unexpected edits '+t)
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
   totals={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(totals==par['scoped_winner_totals'],'no strict rank count change')
   logical=logical_hash(db,{t for t,n in changes.items() if n}|{LEDGER})
  os.replace(v,out)
 need(sha(base)==oldsha,'base changed')
 res=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),source_interval_updates=4,
          changes={k:v for k,v in changes.items() if v},new_documented_winners=4,new_scoped_winners=0,
          scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
          complete=False,global_certified=False,production_changed=False,lexical_points_added=0)
 receipt.write_text(J(res)+'\n');print(J(res))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
