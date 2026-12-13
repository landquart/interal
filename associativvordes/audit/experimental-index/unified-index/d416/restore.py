"""Recover the historical D415 binary without running its pipeline."""
import sqlite3,sys,hashlib,subprocess,tempfile,shutil
from pathlib import Path
def recover(parent,dest):
    archive=Path(__file__).parent/'archive/Interal_D415_dev.sqlite.zst'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!='96a6c74263e5d803a01e8b9c72ce98e7a9367e741c564cc2c31c95d106b2a813':raise ValueError('archive')
    if dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        aux=Path(tmp)/'aux.db'
        subprocess.run(['zstd','-qd',archive,'-o',aux],check=True)
        p=Path(tmp)/'out.db'
        shutil.copyfile(parent,p)
        c=sqlite3.connect(p)
        c.execute('attach ? as old',(str(aux),))
        c.execute('pragma foreign_keys=on')
        with c:
            c.execute('begin immediate')
            ddl=dict(c.execute("select name,sql from old.sqlite_master where name glob 'd415_*'"))
            c.execute(ddl['d415_swow'])
            c.execute(ddl['d415_primary'])
            for t in ['d415_swow','d415_primary','d415_pending']:
                if t=='d415_pending':c.execute(ddl[t])
                c.execute(f'insert into main.{t} select * from old.{t} order by rowid')
            for v in ['d415_chain_review','d415_inputs']:c.execute(ddl[v])
        c.close()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        if h!='684eb876b448314b2350131445548f9cafb58d6ef3928e32de519ebc604a2be7':raise ValueError(h)
        p.rename(dest)
if __name__=='__main__':recover(*map(Path,sys.argv[1:]))
