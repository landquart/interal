"""Append proof locators without changing any prior table."""
from pathlib import Path
import argparse, gzip, hashlib, json, os, shutil, sqlite3, tempfile
from trace import ro, sha, PARENT, dump

ROOT=Path(__file__).resolve().parent
LOCK='d7511996e3c33de8410632b2be654d7bb6e903107381f3817f8cf10405273d8d'
COUNTS=dict(formation_record=5831,formation_proof=4068,formation_anchor=6866,earlier_evidence=4128,
            formation_route=2127,scope_overlay=456,overlay_reference=468)
EXPECTED=dict(COUNTS,formation_history=5831,anchor_path=6866,hold_path=1279)


def inputs():
    raw=gzip.decompress((ROOT/'trace.json.gz').read_bytes())
    if hashlib.sha256(raw).hexdigest()!=LOCK:
        raise ValueError('trace lock')
    return json.loads(raw)


def check(c):
    q=c.execute
    for name,n in EXPECTED.items():
        size=q('select count(*) from '+name).fetchone()[0]
        assert size==n,(name,size,n)
    assert q('pragma main.integrity_check').fetchall()==[('ok',)]
    assert not q('pragma main.foreign_key_check').fetchone()
    for name, in q("select name from parent.sqlite_master where type='table' union select 'catalogue' union select 'membership_register'"):
        sql='select * from {}.'+name
        for a,b in [('parent','main'),('main','parent')]:
            assert not q(sql.format(a)+' except '+sql.format(b)).fetchone(),name
        assert q('select count(*) from parent.'+name).fetchone()==q('select count(*) from main.'+name).fetchone()
    assert not q('select 1 from anchor_path where resolved_model is not current_model').fetchone()
    assert not q("""select census_id,slot from national where status='prior_exact_scope_hold'
             except select census_id,slot from hold_path""").fetchone()
    assert q('select count(distinct membership),sum(recorded_model<>current_model) from anchor_path').fetchone()==(1141,1)
    assert q('select count(*) from formation_history where proofs>0').fetchone()==(4053,)
    assert not q("""select 1 from formation_proof p join formation_history h using(census_id,slot)
                  where p.documented_model is not h.whole_model""").fetchone()
    assert not q("""select 1 from national n join model m on m.id=n.model
                  where n.family<>m.family or n.language<>m.language""").fetchone()
    assert q("select count(*) from formation_history where status='undecided' and model is null").fetchone()==(21,)


def build(parent,dest,dry):
    if not __debug__ or sha(parent)!=PARENT:
        raise ValueError('D419 lock')
    if dest.exists():
        raise FileExistsError(dest)
    data=inputs()
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)/'index.db'
        shutil.copyfile(parent,path)
        c=sqlite3.connect(path,uri=True)
        try:
            c.execute('pragma foreign_keys=on')
            c.execute('attach ? as parent',(ro(parent),))
            c.executescript((ROOT/'schema.sql').read_text(encoding='utf-8'))
            for name in COUNTS:
                rows=data[name]
                c.executemany('insert into '+name+' values('+','.join('?'*len(rows[0]))+')',rows)
            check(c)
            c.commit()
        finally:
            c.close()
        result=dict(counts=EXPECTED,parent=PARENT,sha256=sha(path),sqlite=sqlite3.sqlite_version,input=LOCK,
                    schema=sha(ROOT/'schema.sql'))
        if not dry:
            os.link(path,dest)
        return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('parent',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    print(dump(build(args.parent,args.dest,args.dry_run)))
