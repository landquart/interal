"""Lossless structural intake overlay. Does not select models or change admission."""
from pathlib import Path
import argparse, gzip, hashlib, json, os, shutil, sqlite3, tempfile
from extract_intake import ro, sha, PARENT, dump

ROOT=Path(__file__).resolve().parent
LOCK='6e6e8b281231be1cc66ec8582cb7cf3bd1cd6aadc86c81bef064e64ff81bf73b'
TABLES=('intake_detail','prior_hold','intake_origin','review_event','evidence_target','reading_boundary')
EXPECTED=dict(zip(TABLES,(2133,26,388,39,2225,1)))
EXPECTED.update(intake_path=2133,membership_register=8648,membership_coverage=690,evidence_path=2257)


def inputs():
    raw=gzip.decompress((ROOT/'intake.json.gz').read_bytes())
    if hashlib.sha256(raw).hexdigest()!=LOCK:
        raise ValueError('intake lock')
    return json.loads(raw)


def check(c):
    q=c.execute
    for name,n in EXPECTED.items():
        assert q('select count(*) from '+name).fetchone()==(n,),name
    assert q('pragma main.integrity_check').fetchall()==[('ok',)]
    assert not q('pragma main.foreign_key_check').fetchone()
    for name, in q("select name from parent.sqlite_master where type='table' union select 'catalogue'"):
        sql='select * from {}.'+name
        for a,b in [('parent','main'),('main','parent')]:
            assert not q(sql.format(a)+' except '+sql.format(b)).fetchone(),name
        assert q('select count(*) from parent.'+name).fetchone()==q('select count(*) from main.'+name).fetchone()
    assert q('select count(distinct id),sum(active) from membership_register').fetchone()==(8648,8584)
    assert q('select sum(outside_catalogue),sum(reviewed_outside),sum(without_direct_review) from membership_coverage').fetchone()==(64,19,45)
    assert not q('''select 1 from intake i join witness_link w using(id) join evidence_target e using(evidence_id)
                    where (i.family,i.language)<>(e.family,e.language)''').fetchone()
    assert not q("select id from intake except select id from evidence_path where label_match='same_label'").fetchone()
    assert not q('''select 1 from membership_register m join decision d using(family,language,lexeme,sense)
                    where d.status='excluded' ''').fetchone()
    assert not q('''select 1 from intake_path where (model is not null)<>active''').fetchone()
    assert q("select count(*) from evidence_path where label_match='different_label'").fetchone()==(7,)
    assert dict(q("select disposition,count(*) from membership_register group by 1"))==dict(
        catalogue=8584,reviewed_outside=18,split_reading=1,separate_family_scope=2,intake_only=43)


def build(parent,dest,dry):
    if not __debug__ or sha(parent)!=PARENT:
        raise ValueError('D418 lock')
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
            for name in TABLES:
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
