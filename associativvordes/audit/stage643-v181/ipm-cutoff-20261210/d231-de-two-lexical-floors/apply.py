"""Atomic two dlexDB lexical lower intervals; exact pending ranks only."""
import collections,json,os,shutil,sqlite3,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from apply_bounds import J,sha,logical_hash,RANKS,need
PARENT='fd52048ff6e3f51177e4194d4851789140247db128e93251578d3d934efd3add'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_de_dlex_lexical_lowers_d231'
PARENT_TABLES={POOL,*RANKS,'stage643_exact_de_retained_rosters_d229'}
REV='d231-dlex-v2-exact-case-pos-lexical-lower'
SID='de/dlexdb.lemma.cleaned_ipm6.json'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
MODELS={'stage643:model:flex:de:latin-pivot:reflexus','stage643:model:ten:de:english-pivot:container'}
def payload(c,sql,a):
 rows=c.execute(sql,a).fetchall();need(len(rows)==1,'unique lookup: '+sql);return json.loads(rows[0][0])
def run(base,parent,proof,out,receipt):
 need(not out.exists() and not receipt.exists(),'do not overwrite existing outputs')
 oldsha=sha(base);par=json.loads(parent.read_text())
 need(par['physical_sha256']==oldsha and par['logical_sha256']==PARENT,'parent receipt lock')
 with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  need(logical_hash(db,PARENT_TABLES)==PARENT,'parent logical lock')
 need(subprocess.check_output([sys.executable,str(HERE/'typed_receipt.py'),str(base)])==proof.read_bytes(),'exact typed proof replay mismatch')
 data=json.loads(proof.read_text())
 need(set(data['blocked'])=={'Attraktion'},'distinct same-POS Attraktion must remain held')
 need({x['model'] for x in data['records']}==MODELS and len(data['records'])==2,'scope isolation')
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('PRAGMA foreign_keys=ON')
   db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   db.execute(f'CREATE TABLE {LEDGER}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
   changes=collections.Counter()
   def update(table,statement,args):
    n=db.execute(f'UPDATE {table} '+statement,args).rowcount
    need(n==1,'wrong write key: '+table);changes[table]+=n
   for x in sorted(data['records'],key=lambda x:x['lexeme']):
    i,m,mid=x['lexeme'],x['model'],x['scope']; F=x['new_F']; oldF=x['old_F']
    lo,cap=x['source_after'][SID];oldlo,oldcap=x['source_before'][SID]
    need(0<lo<cap==oldcap and oldlo==oldF[0]==0 and 0<F[0]<F[1]==oldF[1] and x['lexical_point_IPM'] is None,'only rigorous nonpoint lower')
    ev=payload(db,'SELECT evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,SID))
    qev={'evidence_id':f'{REV}:{i}:{SID}','source':SID,'IPM':[lo,cap],'prior_IPM':[oldlo,oldcap],
         'scope':x['source_scope'],'source_sha256':'250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4',
         'original_lemma_sha256':data['source_lemma_sha256'],'original_pos_sha256':data['source_tagged_sha256'],
         'proof_sha256':sha(proof),'accepted_floor_token_rows':x['accepted_floor_token_rows'],
         'lexical_point_IPM':None,'sense_IPM_certified':False}
    ev.setdefault('proofs',[]).append(qev)
    ev.update(IPM=[lo,cap],frequency_revision=REV)
    update('ipm_lexeme_source','SET ipm_lower=?,state=?,evidence=? WHERE lexeme_id=? AND source_id=? AND ipm_lower=0 AND ipm_upper=? AND lexical_point_ipm IS NULL',(lo,REV,J(ev),i,SID,cap))
    update('stage643_membership_ipm','SET ipm_lower=?,state=? WHERE scope=? AND lexeme_id=? AND source_id=? AND ipm_lower=0 AND ipm_upper=? AND lexical_point_ipm IS NULL',(lo,REV,mid,i,SID,cap))
    for table,key in (('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')):
     p=payload(db,f'SELECT payload FROM {table} WHERE {key}=?',(i,))
     need(p['IPM']==x['source_before'] and p['F']==oldF and not p['typed_frequency'] and not p.get('conflicts'),'frozen frequency profile drift')
     p.update(F=F,source_F=F,IPM=x['source_after'],categories=x['categories'],typed_frequency=True,frequency_revision=REV)
     if table=='ipm_lexeme':
      need(not p.get('sense_IPM_certified'),'previous sense IPM flag');p.setdefault('source_evidence',[]).append(qev)
      update(table,f'SET F_lower=?,F_upper=?,payload=? WHERE {key}=?',(*F,J(p),i))
     else:update(table,f'SET payload=? WHERE {key}=?',(J(p),i))
    update('binding','SET F_lower=?,F_upper=?,typed_frequency=1 WHERE membership_id=? AND model_id=? AND F_lower=0 AND typed_frequency=0',(*F,mid,m))
    p=payload(db,'SELECT payload FROM model WHERE id=?',(m,));c,=p['candidates']
    need(c['lexeme']==i and c['F']==oldF and not c['exact_lexeme_frequency'] and
         p['working_representative'] is None and not p['global_representative_certified'] and p[FLAG],
         'pending model drift')
    c.update(F=F,exact_lexeme_frequency=True)
    update('model','SET payload=? WHERE id=?',(J(p),m))
    for t in RANKS:
     r=payload(db,f'SELECT payload FROM {t} WHERE model=?',(m,))
     q=payload(db,f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m))
     cd,=r['documented_candidates'];need(cd['lexeme']==i and cd['F']==oldF and not cd['typed_frequency'],'rank identity drift')
     need(r[FLAG] and r[STRICT] is None and q['strict_recorded_representative'] is None and q['status']=='coverage_recheck_required' and
          all(not z['coverage_complete'] and not z['global_certified'] for z in (r,q)),'cannot promote without separate coverage')
     need(r['frequency_bounds']==oldF and q['representative_F_lower']==0 and
          r['documented_representative']==q['documented_representative']==i,'pending prior comparison drift')
     old_rosters={k:J(q.get(k)) for k in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors','status','coverage_complete','global_certified')}
     old_open={k:J(r.get(k)) for k in ('open_internal_competitors','open_external_competitors','open_prior_competitors',FLAG,STRICT)}
     arch=x['archived_competitor_blockers'][t]
     arows=db.execute("select payload from stage643_archive_POS_disposition where rank_table=? and model=?",(t,arch['predecessor'])).fetchall()
     import hashlib
     need(len(arows)==1 and hashlib.sha256(arows[0][0].encode()).hexdigest()==arch['prior_archive_sha256'],'archived same-branch competitors changed')
     need(arch['unresolved_candidate_upper_caps'] and min(arch['unresolved_candidate_upper_caps'].values())>F[1],'unresolved comparator blocks rank')
     cd.update(F=F,typed_frequency=True);r['frequency_bounds']=F;q['representative_F_lower']=F[0]
     need(old_rosters=={k:J(q.get(k)) for k in old_rosters} and old_open=={k:J(r.get(k)) for k in old_open},'active rank/pool roster was altered')
     update(t,'SET payload=? WHERE model=?',(J(r),m))
     update(POOL,'SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(i,SID,J(dict(record=x,evidence=qev,no_rank_promotion=True))))
   db.commit()
   need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
    for a,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if changes[t]:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(changes[t],)],'unexpected edits '+t)
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
   totals={t:db.execute(f'SELECT count(*) FROM {t} WHERE json_extract(payload,?) IS NOT NULL',(f'$.{STRICT}',)).fetchone()[0] for t in RANKS}
   nat={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(totals==par['scoped_winner_totals'] and nat==par['scoped_national_winner_totals'],'no certified count delta')
   logical=logical_hash(db,{t for t,n in changes.items() if n}|{LEDGER})
  os.replace(v,out)
 need(sha(base)==oldsha,'base changed')
 res=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),source_interval_updates=2,
          changes={k:v for k,v in changes.items() if v},new_scoped_winners=0,scoped_winner_totals=totals,scoped_national_winner_totals=nat,
          complete=False,global_certified=False,production_changed=False,lexical_points_added=0,sense_points_added=0)
 with receipt.open('x') as x:x.write(J(res)+'\n')
 print(J(res))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
