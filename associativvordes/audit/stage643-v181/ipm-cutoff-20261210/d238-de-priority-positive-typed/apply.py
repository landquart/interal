"""Apply the three D238 proof-bearing positive typed intervals; do not broaden them."""
import argparse,hashlib,json,math,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from apply_bounds import J,need,logical_hash,RANKS,sha,recalc,documented
PARENT='092520fda889cc00628ce4c99e34fb02da026793df4de4311c187402e95b0037'
SOURCE='de/dlexdb.lemma.cleaned_ipm6.json'
LEDGER='stage643_de_exact_typed_priority_d238'
POOL='stage643_current_recorded_pool'
OLD_SOURCE_LEDGER='stage643_en_sanitas_recorded_bnc_caps_d237'
REV='d238-dlex-v2-positive-typed-nonpoint-interval'
GOOD='unique_in_documented_and_current_recorded_pool'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
KEYS={'Uniform','Interdependenz','heterodox'}
def read(db,t,column,where,args):
 rows=db.execute(f'SELECT {column} FROM {t} WHERE {where}',args).fetchall();need(len(rows)==1,'exact key '+t)
 p,=rows[0];return json.loads(p),hashlib.sha256(p.encode()).hexdigest()
def same(a,b):
 return len(a)==len(b) and all(abs(x-y)<1e-10 for x,y in zip(a,b))
def run(a):
 par=json.loads(a.parent.read_text())
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT,'D237 exact parent')
 checks=json.loads(a.lock.read_text())
 need(sha(a.proof)==checks['sha256'],'exact source compile receipt')
 spec=json.loads(a.proof.read_text())
 rec=spec['records'];need(KEYS=={r['word'] for r in rec}|{h[1] for h in spec['held']} and not spec['coverage_changed'],'three supported canonical scopes')
 a.out.mkdir(parents=True,exist_ok=False)
 out=a.out/'D238.sqlite'
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on')
   db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,{POOL,OLD_SOURCE_LEDGER})==PARENT,'D237 logical state')
   db.execute(f'CREATE TABLE {LEDGER}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
   edit={};winners={t:[] for t in RANKS};holds=[]
   def up(t,sql,args):
    need(db.execute(f'UPDATE {t} '+sql,args).rowcount==1,'one exact write '+t)
    edit[t]=edit.get(t,0)+1
   cfg={j:dict(category=k) for j,k in db.execute("select id,category from ipm_source where language='de'")}
   for z in rec:
    i,w,m,mid,sense=[z[k] for k in ('id','word','model','scope','sense')]
    need(z['source']==SOURCE and not z['sense_point'] and z['positive_only_whole_native_lexical'],'canonical lexical evidence')
    need(db.execute('select lexeme_id,sense_id from membership where id=?',(mid,)).fetchone()==(i,sense),'exact admitted scope')
    need(db.execute('select id from membership where lexeme_id=?',(i,)).fetchall()==[(mid,)],'no unintended reuse in a different membership')
    old={sid:[l,h] for sid,l,h in db.execute('select source_id,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=?',(i,))}
    lo,hi=z['source_interval'];need(old==z['old_source'] and old[SOURCE]==[0,hi] and 0<lo<hi,'source interval is strictly narrower')
    F0,_=recalc(cfg,old);F,cats=recalc(cfg,z['source_after'])
    need(same(F0,z['old_F']) and same(F,z['F']) and F0[0]<F[0] and abs(F0[1]-F[1])<1e-10,'canonical F arithmetic')
    p0,_=read(db,'ipm_lexeme_source','evidence','lexeme_id=? AND source_id=?',(i,SOURCE))
    need(not p0.get('conflicts'),'unresolved prior source conflict')
    ev=dict(evidence_id=f'{REV}:{i}:{SOURCE}',lexeme=i,source=SOURCE,IPM=[lo,hi],prior_IPM=[0,hi],
      lexical_point=False,sense_IPM_certified=False,source_proof_sha256=checks['sha256'],exact_accepted_rows=z['accepted_rows'])
    p0.setdefault('proofs',[]).append(ev);p0.update(IPM=[lo,hi],frequency_revision=REV)
    up('ipm_lexeme_source','SET ipm_lower=?,state=?,evidence=? WHERE lexeme_id=? AND source_id=? AND lexical_point_ipm IS NULL',(lo,REV,J(p0),i,SOURCE))
    up('stage643_membership_ipm','SET ipm_lower=?,state=? WHERE scope=? AND lexeme_id=? AND source_id=? AND lexical_point_ipm IS NULL',(lo,REV,mid,i,SOURCE))
    for table,key in (('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')):
     p,_=read(db,table,'payload',key+'=?',(i,));need(same(p['F'],F0) and p['IPM']==old and not p['typed_frequency'] and not p.get('conflicts'),'profile pin')
     p.update(F=F,source_F=F,IPM=z['source_after'],categories=cats,typed_frequency=True,frequency_revision=REV)
     if table=='ipm_lexeme':
      p.setdefault('source_evidence',[]).append(ev);up(table,f'SET F_lower=?,F_upper=?,payload=? WHERE {key}=?',(*F,J(p),i))
     else:up(table,f'SET payload=? WHERE {key}=?',(J(p),i))
    up('binding','SET F_lower=?,F_upper=?,typed_frequency=1 WHERE membership_id=? AND model_id=? AND typed_frequency=0',(*F,mid,m))
    p,_=read(db,'model','payload','id=?',(m,))
    x,=(x for x in p['candidates'] if x['lexeme']==i)
    if same(x['F'],F0) and not x['exact_lexeme_frequency']:
     x.update(F=F,exact_lexeme_frequency=True);up('model','SET payload=? WHERE id=?',(J(p),m))
    else:holds.append([m,i,'retained mismatched structural payload historical F'])
    for t in RANKS:
     r,rp=read(db,t,'payload','model=?',(m,));q,qp=read(db,POOL,'payload','rank_table=? AND model=?',(t,m));oldcap,ap=read(db,'stage643_original_cap_model_disposition','payload','rank_table=? AND model=?',(t,m))
     gd=z['ranks'][t];need([rp,qp,ap]==[gd['rank_sha256'],gd['pool_sha256'],gd['archive_sha256']],'exact live/archive rosters')
     x,=(x for x in r['documented_candidates'] if x['lexeme']==i)
     need(same(x['F'],F0) and not x['typed_frequency'] and not q['global_certified'] and not r['global_certified'] and not q['coverage_complete'] and not r['coverage_complete'],'bounded phase constraints')
     need(not q['strict_recorded_representative'] and r[STRICT] is None,'priority cells are not complete')
     x.update(F=F,typed_frequency=True)
     bound,poss,winner=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
     # Only an exact archived roster with unchanged model scope may prove a scoped new winner.
     held=[e for e in q['unbounded_or_overlapping_recorded_competitors'] if e[-1]>=bound[0]]
     can=gd['strict_scoped_certification_possible'] and winner==i and not held
     if can:
      need(not r[FLAG] and not oldcap['coverage_recheck_required'] and q['recorded_competitors']==oldcap['recorded_competitors']
        and {x['lexeme'] for x in r['documented_candidates']}=={x['lexeme'] for x in oldcap['documented_candidates']}
        and bound[0]>max(gd['comparison_max_documented_upper'],gd['comparison_max_recorded_upper']),'strict authoritative recorded roster')
      state=GOOD;winners[t].append(m)
     else:state='documented_intervals_overlap' if not winner else 'coverage_recheck_required' if r[FLAG] or not gd['archive_roster_matched'] else 'recorded_competitor_not_strictly_bounded'
     r.update(documented_representative=winner,frequency_bounds=bound,possible_documented_representatives=poss,
              current_recorded_pool_status=state,recorded_pool_proof_table=LEDGER)
     r[STRICT]=winner if can else None
     q.update(documented_representative=winner,possible_documented_representatives=poss,representative_F_lower=bound[0] if winner else None,
              status=state,strict_recorded_representative=winner if can else None,
              unbounded_or_overlapping_recorded_competitors=held)
     up(t,'SET payload=? WHERE model=?',(J(r),m));up(POOL,'SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(i,SOURCE,J(z)))
   db.commit()
   need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,vv in (('main','orig'),('orig','main')):
     d=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {vv}."{t}"'
     if t in edit:need(db.execute(f'SELECT count(*) FROM ({d})').fetchone()==(edit[t],),'exact changes '+t)
     else:need(db.execute(f'SELECT 1 FROM ({d}) LIMIT 1').fetchone() is None,'unrelated scope drift '+t)
   totals={t:par['scoped_winner_totals'][t]+len(winners[t]) for t in RANKS}; nat={t:par['scoped_national_winner_totals'][t]+len(winners[t]) for t in RANKS}
   for t in RANKS:
    for national,dst in ((False,totals),(True,nat)):
     filt=" AND json_extract(payload,'$.language') IN ('en','de','ru')" if national else ''
     got=db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL"+filt,(t,)).fetchone()[0]
     need(got==dst[t],'representative totals')
   logic=logical_hash(db,set(edit)|{LEDGER})
  os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=totals,scoped_national_winner_totals=nat,
   new_scoped_models={t:sorted(winners[t]) for t in RANKS},updates=edit,source_intervals=len(rec),held=spec['held'],structural_payload_holds=holds,
   production_changed=False,global_certified=False,complete=False,membership_changes=0,lexical_points_added=0,sense_points_added=0,
   integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
