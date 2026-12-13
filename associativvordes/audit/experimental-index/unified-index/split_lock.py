"""Generate a development allow-list from the original split before enrichment."""
import sqlite3,hashlib,json,gzip,base64
from pathlib import Path
src=Path('v25/intake-v25.sqlite')
with src.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='43f84c544a47c17993f2e11ef9e4ebc50151896588b35f67f28b917ec29e7081'
q=sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True).execute
a={}
for part,n in [('development',7651),('internal_validation',1832),('archive_quarantine',3757)]:
    rows=q('select id,family,lexeme_id,sense_id,language from archival_diagnostic where split=? order by id',(part,)).fetchall()
    assert len(rows)==n
    a[part]=rows
assert not set(x[1] for x in a['development'] if x[1] is not None) & set(x[1] for x in a['internal_validation'])
assert not set(x[2] for x in a['development']) & set(x[2] for x in a['internal_validation'])
def encode(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode()
meta={k:[len(v),hashlib.sha256(encode(v)).hexdigest()] for k,v in a.items()}
meta['families']=sorted(set(x[1] for x in a['development'] if x[1] is not None))
meta['memberships']=sorted(int(x[0].split(':')[-1]) for x in a['development'])
print(hashlib.sha256(encode(meta)).hexdigest())
Path('split.b64').write_bytes(base64.b64encode(gzip.compress(encode(meta),mtime=0)))
