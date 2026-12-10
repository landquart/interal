"""Preserve original competitor and user routes, certify only exact recorded scopes."""
import argparse,hashlib,json,math,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='8ea5fb70ffd7009c6832ecc01bebc34a634692cb08fcf24cbbbef9d4017292eb'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_national_recorded_rosters_d283'
OLD='coverage_recheck_required'
GOOD='unique_in_documented_and_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
T0={POOL,*RANKS,'stage643_exact_national_recorded_rosters_d282'}
AUTHORIZED={'stage643:model:struct:de:latin-pivot:constructio','stage643:model:ced:en:prefix:intensive:con'}
HIST='stage643_national_history_evidence'
def load(p):return json.loads(p.read_bytes())
def ht(s):return hashlib.sha256(s.encode()).hexdigest()
def run(a):
 par=load(a.parent); lock=load(a.lock); proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==lock['sha256'],'exact parent/packet pins')
 rows=proof['records'];ms={z['model'] for z in rows};need(ms and ms<=AUTHORIZED,'exact explicitly audited model set')
 need({(z['rank_table'],z['model']) for z in rows}=={(t,m) for t in RANKS for m in ms} and len(rows)==len(ms)*2,'identical model set on two projections')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'base logical state')
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for z in sorted(rows,key=lambda a:(a['rank_table'],a['model'])):
    t,m,w=z['rank_table'],z['model'],z['winner']
    pl,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(m,)).fetchone()
    pq,=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m)).fetchone()
    need(ht(pl)==z['live_rank_sha256'] and ht(pq)==z['live_q_sha256'],'exact live row changes require new proof')
    for lockrow in z['archive_locks']:
     table,sql,args,h=lockrow
     s,=db.execute(f'SELECT payload FROM {table} WHERE {sql}',args).fetchone()
     need(ht(s)==h,'exact archived data lock')
    r,q=map(json.loads,(pl,pq)); floor=q['representative_F_lower']
    zc,=(x for x in r['documented_candidates'] if x['lexeme']==w)
    need(zc['typed_frequency'] and zc['F'][0]==floor and zc['F']==z['F'] and r['frequency_bounds'][0]==floor,'exact typed incumbent')
    need(q['documented_representative']==r['documented_representative']==w and q['possible_documented_representatives']==r['possible_documented_representatives']==[w],'unique current documented candidate')
    need(q['status']==r['current_recorded_pool_status']==OLD and r[FLAG] and r[STRICT] is None and q['strict_recorded_representative'] is None,'prior coverage-only hold')
    need(all(not v['coverage_complete'] and not v['global_certified'] for v in (r,q)),'coverage not global')
    need(q['recorded_competitors']==z['live_edges'] and q['unbounded_or_overlapping_recorded_competitors']==z['held_edges'],'exact current compared roster')
    upper=z['maximum_possible_F'];need(math.isfinite(upper) and 0<=upper<floor and z['recorded_only'] and not z['global_certified'],'strict historical upper proof')
    new=z['new_edges']; guards=z.get('structural_rank_only_guards',[])
    excluded=[g['original_edge_preserved'] for g in guards]
    need(all(g['exact_experimental_comparison_only'] and g['original_F_upper_not_a_zero']==g['original_edge_preserved'][-1]>floor and
      g['no_scope_removed_or_admitted'] for g in guards),'scope-local structural rank proofs only')
    need(len(excluded)==len(set(map(tuple,excluded))) and all(e in z['held_edges'] for e in excluded),'scope-local held edges only')
    surviving=[e for e in q['recorded_competitors'] if e not in excluded]
    need(len(new)==len(surviving) and all(a[:3]==b[:3] and 0<=b[-1]<=a[-1] for a,b in zip(surviving,new)) and all(e[-1]<floor for e in new),'only strict conservative ranking upper changes')
    need(sum(a[-1]>b[-1] for a,b in zip(surviving,new))+len(excluded)==len(z['held_edges']),'all exact bounded or separately routed recorded edges')
    q.update(recorded_competitors=new,unbounded_or_overlapping_recorded_competitors=[])
    if guards:q.update(structurally_ineligible_archived_comparison=guards,original_recorded_pool_preserved_in_proof=LEDGER)
    r.update({STRICT:w,'current_recorded_pool_status':GOOD,'recorded_pool_proof_table':LEDGER})
    q.update(status=GOOD,strict_recorded_representative=w)
    db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),m))
    db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,m,J(z)))
   evidence=proof['historical_evidence'];k=evidence['finding']['scope']
   need(k=='et11:membership:3975' and not evidence['admission_or_binding_change'] and evidence['protected_unchanged'],'evidence-only protected exact scope')
   prior,=db.execute('SELECT payload FROM stage643_national_residual_reconciliation WHERE id=?',(k,)).fetchone()
   need(ht(prior)==evidence['parent_reconciliation_SHA'] and json.loads(prior)['locked'],'prior authoritative hold intact')
   db.execute(f'INSERT INTO {HIST} VALUES (?,?)',(k,J(evidence)))
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   edit={t:len(ms) for t in RANKS};edit[POOL]=len(rows)
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     d=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if t==HIST:need(db.execute(f'SELECT count(*) FROM ({d})').fetchone()==(int(u=='main'),),'exact one additive history receipt')
     elif t in edit:need(db.execute(f'SELECT count(*) FROM ({d})').fetchone()==(edit[t],),'exact changes '+t)
     else:need(db.execute(f'SELECT 1 FROM ({d}) LIMIT 1').fetchone() is None,'unrelated scope drift '+t)
   totals={};nat={}
   for t in RANKS:
    totals[t]=db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
    nat[t]=db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0]
    need(totals[t]==par['scoped_winner_totals'][t]+len(ms) and nat[t]==par['scoped_national_winner_totals'][t]+len(ms),'exact scoped count')
   edit[HIST]=1
   logic=logical_hash(db,set(edit)|{LEDGER})
  out=a.out/'D283.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=totals,scoped_national_winner_totals=nat,new_scoped_models=sorted(ms),
    changed_tables=edit,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,
    membership_changes=0,source_interval_changes=0,integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
