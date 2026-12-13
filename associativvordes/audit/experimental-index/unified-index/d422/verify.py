"""Offline cross-version verification. Run inside the repository with Python 3.11+."""
from pathlib import Path
import hashlib, json, shutil, sqlite3, subprocess, sys, tempfile, zipfile

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify():
    if not __debug__:
        raise ValueError('enable assertions')
    for version in range(416,423):
        subprocess.run([sys.executable,'test_index.py'],cwd=BASE/f'd{version}',check=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        reference=tmp/'reference.tar.xz'
        repo=BASE/'d416'
        with reference.open('xb') as f:
            for i,line in enumerate((repo/'reference.sha256').read_text().splitlines(),1):
                expected,name=line.split()
                assert name==f'reference/database.tar.xz.part{i:03d}' and digest(repo/name)==expected
                with (repo/name).open('rb') as part:
                    shutil.copyfileobj(part,f)
        for version in (421,422):
            with zipfile.ZipFile(BASE/f'd{version}'/'interal.zip') as archive:
                archive.extract('interal.sqlite',tmp/str(version))
        final=tmp/'422/interal.sqlite'
        subprocess.run([sys.executable,repo/'check_reference.py',reference,final],check=True)
        rebuilt=tmp/'rebuilt.db'
        result=json.loads(subprocess.check_output([sys.executable,ROOT/'build.py',
                         tmp/'421/interal.sqlite',reference,rebuilt]))
        receipt=json.loads((ROOT/'receipt.json').read_text())
        assert result['counts']==receipt['counts']
        if receipt['sqlite']==sqlite3.sqlite_version:
            assert digest(rebuilt)==digest(final)==receipt['sha256']
        else:
            db=sqlite3.connect(final.as_uri()+'?mode=ro',uri=True)
            db.execute('attach ? as rebuilt',(rebuilt.as_uri()+'?mode=ro',))
            for t, in db.execute("select name from sqlite_master where type='table'"):
                for a,b in [('main','rebuilt'),('rebuilt','main')]:
                    assert not db.execute(f'select * from {a}.{t} except select * from {b}.{t}').fetchone(),t
                assert db.execute('select count(*) from main.'+t).fetchone()==db.execute('select count(*) from rebuilt.'+t).fetchone()
            db.close()
        print('D416–D422 OK', digest(final))


if __name__=='__main__':
    verify()
