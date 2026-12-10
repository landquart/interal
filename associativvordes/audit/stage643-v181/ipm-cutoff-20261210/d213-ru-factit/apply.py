"""Atomically apply only the RU factit recorded external comparison cap."""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,logical_hash,RANKS,need
HERE=Path(__file__).resolve().parent
PARENT='d388e8ac278a8c602907d2ab456edd06827a424bc4bf269449e2a024a681aa7f'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_ru_factit_external_cap_d213'
PARENT_TABLES={POOL,*RANKS,'stage643_exact_ru_ced_and_extradition_d211'}
MODEL='stage643:model:fac:ru:latin-pivot:factum-nominalization'
WINNER='et11:lexeme:1390'
FLOOR=85.08795205080557
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
ROSTER=[['external','фактить',100,100],['external','фактить\tverb',100,100],['prior:outside_open',None,100,100.0]]
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def get(db,q,z):return db.execute(q,z).fetchone()[0]
def apply_rows(r,p,proof,rk,top):
    need(h(r)==rk['rank_sha256'] and h(p)==rk['rank_pool_sha256'],'exact rank payload drift')
    r,p=map(json.loads,(r,p))
    need(r['model']==p['model']==rk['model']==MODEL and r['documented_representative']==p['documented_representative']==rk['winner']==WINNER
         and p['representative_F_lower']==rk['winner_floor']==FLOOR and 0<top<FLOOR and proof['not_global'] is True and proof['admission_untouched'] is True,
         'wrong winner/model or non-strict cap')
    need(r[FLAG] and r[STRICT] is None and p['strict_recorded_representative'] is None and
        all(not x['coverage_complete'] and not x['global_certified'] for x in (r,p)), 'scope drift')
    need(r['open_external_competitors']==[['фактить',100],['фактить\tverb',100]]
         and r['open_prior_competitors']==[['outside_open',None,100]] and not r['open_internal_competitors']
         and p['recorded_competitors']==p['unbounded_or_overlapping_recorded_competitors']
         ==rk['proposed_update_exact_bare_typed_and_proven_prior_alias']==ROSTER,'open roster drift')
    need(max(w['F'][1] for w in r['documented_candidates'] if w['lexeme']!=WINNER)<FLOOR,'documented competition remains')
    r.update({STRICT:WINNER,'current_recorded_pool_status':GOOD,'open_external_competitors':[],'open_prior_competitors':[]})
    p.update(status=GOOD,strict_recorded_representative=WINNER,unbounded_or_overlapping_recorded_competitors=[],
       recorded_competitors=[[*q[:3],top] for q in ROSTER])
    return r,p
def run(base,parent,raw,approved,sub,native,proof,out,receipt):
    need(not out.exists() and not receipt.exists(),'unsafe output overwrite')
    par=json.loads(parent.read_text()); initial=sha(base)
    need(par['physical_sha256']==initial and par['logical_sha256']==PARENT,'source parent not receipted')
    with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        need(logical_hash(db,PARENT_TABLES)==PARENT,'source parent logical identity changed')
    need(subprocess.check_output([sys.executable,str(HERE/'replay.py'),*map(str,(base,raw,approved,sub,native))])==proof.read_bytes(),'exact corpus and graph replay drift')
    y=json.loads(proof.read_text()); top=y['F_upper']
    need({z['rank_table'] for z in y['rank_rows']}==set(RANKS) and len(y['rank_rows'])==2,'projection roster')
    changes={POOL:2,**{t:1 for t in RANKS}}
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        v=Path(tmp)/'out.sqlite';shutil.copyfile(base,v)
        with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
            db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
            for z in y['rank_rows']:
                t=z['rank_table']
                r,p=apply_rows(get(db,f'SELECT payload FROM {t} WHERE model=?',(MODEL,)),get(db,f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,MODEL)),y,z,top)
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),MODEL))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(p),t,MODEL))
                db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,MODEL,J(dict(checked=z,proof_sha256=sha(proof),F_upper=top,
                    updated_recorded_competitors=p['recorded_competitors'],global_certified=False,admission_untouched=True))))
            db.commit()
            need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite integrity check')
            for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
                for x,y0 in (('main','orig'),('orig','main')):
                    diff=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y0}."{t}"'
                    if t in changes:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(changes[t],)],'unexpected edits '+t)
                    else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
            totals={t:db.execute(f'SELECT count(*) FROM {t} WHERE json_extract(payload,?) IS NOT NULL',(f'$.{STRICT}',)).fetchone()[0] for t in RANKS}
            nat={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
            need(all(par['scoped_winner_totals'][t]+1==totals[t] and par['scoped_national_winner_totals'][t]+1==nat[t] for t in RANKS),'winner census mismatch')
            logical=logical_hash(db,set(changes)|{LEDGER})
        os.replace(v,out)
    need(sha(base)==initial,'parent changed on disk')
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),new_models=1,updated_comparison_edges=6,
       scoped_winner_totals=totals,scoped_national_winner_totals=nat,complete=False,global_certified=False,production_changed=False,member_or_frequency_writes=0)
    receipt.write_text(J(result)+'\n');print(J(result))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
