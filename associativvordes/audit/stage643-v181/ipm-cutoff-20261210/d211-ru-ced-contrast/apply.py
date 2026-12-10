#!/usr/bin/env python3
"""Atomically record only D211's three model proofs in both rank projections."""
from pathlib import Path
import json,os,shutil,sqlite3,sys,tempfile,subprocess
from compile import compile as prove,b
ro,h,RANKS,ck=b.ro,b.h,b.T,b.ck
HERE=Path(__file__).resolve().parent
MODELS={'stage643:model:ced:ru:latin-pivot:processus','stage643:model:ced:ru:latin-pivot:processio','stage643:model:da:ru:documented-postroot:extradition'}
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,logical_hash
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_ru_ced_and_extradition_d211'
PARENT='c50bdd1c1c50764de735f943b648a57987f4540d8ac83983707f9b9043222ea1'
PARENT_TABLES={POOL,*RANKS,'stage643_exact_ru_recorded_rosters_d209'}
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'

def run(base,parent,proof,extra,out,receipt):
    ck(not out.exists() and not receipt.exists(),'unsafe output overwrite')
    par=json.loads(parent.read_text()); initial=sha(base)
    ck(par['physical_sha256']==initial and par['logical_sha256']==PARENT,'source parent not receipted')
    y=json.loads(proof.read_text())
    with ro(base) as db:
        ck(logical_hash(db,PARENT_TABLES)==PARENT,'source parent logical identity changed')
        pins=json.loads((HERE/'locks.json').read_text())
        ck(J(prove(db,pins,pins['raw']))==J(y),'exact CED owner + pinned census must replay')
    script=HERE.parent/'d210-ru-extradition-proof'/'compile.py'
    ck(subprocess.check_output([sys.executable,str(script),str(base)])==extra.read_bytes(),'exact extradition must replay')
    rows={(p['rank_table'],p['model']):p for p in y['models']+json.loads(extra.read_text())['models']}
    ck(len(rows)==6 and set(rows)=={(t,m) for t in RANKS for m in MODELS},'only named three models x both rank projections')
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        f=Path(tmp)/'D211.sqlite';shutil.copyfile(base,f)
        with sqlite3.connect(f.resolve().as_uri(),uri=True) as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
            db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL, PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
            for (t,m),p in sorted(rows.items()):
                (rr,)=db.execute(f'SELECT payload FROM {t} WHERE model=?',(m,)).fetchone()
                (pp,)=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m)).fetchone()
                r,z=map(json.loads,(rr,pp))
                ck(h(rr)==p['rank_payload_sha256'] and h(pp)==p['current_recorded_pool_sha256'] and
                   r[FLAG] and r[STRICT] is None and not z['recorded_competitors'] and z['strict_recorded_representative'] is None and
                   0<=p['maximum_possible_F']<p['F'][0] and
                   all(not x['coverage_complete'] and not x['global_certified'] for x in (r,z)),'scoped rank and archive flags changed')
                w=p['winner']
                # This is recorded-cohort strictness only. Preserve the broad coverage flag.
                r.update({STRICT:w,'current_recorded_pool_status':GOOD})
                z.update(status=GOOD,strict_recorded_representative=w)
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),m))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(z),t,m))
                db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,m,J(p)))
            db.commit()
            ck(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite integrity check')
            changed={POOL:6,**{t:3 for t in RANKS}}
            for (t,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
                for x,y0 in (('main','orig'),('orig','main')):
                    query=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y0}."{t}"'
                    if t in changed:ck(db.execute(f'SELECT count(*) FROM ({query})').fetchall()==[(changed[t],)],'wrong delta '+t)
                    else:ck(db.execute(f'SELECT 1 FROM ({query}) LIMIT 1').fetchone() is None,'unapproved delta '+t)
            national={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
            total={t:db.execute(f'SELECT count(*) FROM {t} WHERE json_extract(payload,?) IS NOT NULL',(f'$.{STRICT}',)).fetchone()[0] for t in RANKS}
            ck(all(total[t]==par['scoped_winner_totals'][t]+3 and national[t]==par['scoped_national_winner_totals'][t]+3 for t in RANKS),'winner delta')
            logical=logical_hash(db,{*changed,LEDGER})
        os.replace(f,out)
    ck(sha(base)==initial,'original DB bytes changed')
    report=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),extradition_proof_sha256=sha(extra),new_models=3,
        complete=False,global_certified=False,production_changed=False,member_or_frequency_writes=0,
        scoped_national_winner_totals=national,scoped_winner_totals=total)
    with receipt.open('x') as x:x.write(J(report)+'\n')
    print(J(report))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
