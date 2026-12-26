"""Replay frozen r17 index decisions, not the upstream linguistic research. Python 3 stdlib.
python r17replay.py r16-index.zip r17-delta.sql.gz new-r17.sqlite reference-r17-index.zip
Source/final archives are both named d424-index.zip in their respective Git commits.
"""
import pathlib,hashlib,sys,sqlite3,gzip,zipfile
from pathlib import Path
base,delta,dest,ref=map(Path,sys.argv[1:5])
assert not dest.exists() and hashlib.sha256(base.read_bytes()).hexdigest()=='7b29c9990524459f0562d296385999a767126f648e8baf9d57ad6995f7b2241e'
with zipfile.ZipFile(base) as z:dest.write_bytes(z.read('d424-index.sqlite'))
db=sqlite3.connect(dest);db.executescript(gzip.decompress(delta.read_bytes()).decode());assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
expected=sqlite3.connect(':memory:');expected.deserialize(zipfile.ZipFile(ref).read('d424-index.sqlite'))
# Check every DDL declaration and every row, including BLOB-valued v5 bitmaps, directly rather than relying on SQLite page layout.
a=list(db.execute('select type,name,sql from sqlite_master order by type,name'));b=list(expected.execute('select type,name,sql from sqlite_master order by type,name'));assert a==b
for t,n,_ in a:
 if t!='table' or n.startswith('sqlite_'):continue
 stmt='select * from "'+n.replace('"','""')+'"';assert list(db.execute(stmt))==list(expected.execute(stmt)),n
print('All schema objects, table rows, and binary evidence layers match.');print(db.execute('select disposition,count(*) from final_key_ledger group by 1').fetchall())
