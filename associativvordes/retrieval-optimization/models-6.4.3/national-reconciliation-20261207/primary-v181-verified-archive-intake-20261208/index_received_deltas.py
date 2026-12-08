"""Index immutable V181 chain inputs without executing an uploaded archive."""
import argparse, gzip, hashlib, json, os, shutil, struct, tempfile, zipfile
from pathlib import Path
MAGIC=b'INTERAL643\x00PAGEDELTA\x01'
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--chain',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--from-version',type=int,required=True)
p.add_argument('archives',type=Path,nargs='+')
a=p.parse_args()
chain=json.loads(a.chain.read_text())
assert all(x['version']==y['from_version'] and x['output_sha256']==y['input_sha256'] for x,y in zip(chain,chain[1:]))
a.out.mkdir(parents=True,exist_ok=True)
need={r['delta_sha256']:r for r in chain}
have={}
for archive in a.archives:
 with zipfile.ZipFile(archive) as z:
  for member in z.infolist():
   if not(member.filename.endswith('.delta.gz') and 0<member.file_size<256*1024*1024):continue
   with tempfile.TemporaryFile() as staging, z.open(member) as f:
    shutil.copyfileobj(f,staging,2**20)
    staging.seek(0)
    digest=hashlib.file_digest(staging,'sha256').hexdigest()
    if digest not in need:continue
    r=need[digest]
    staging.seek(0)
    with gzip.GzipFile(fileobj=staging) as gz:
      if gz.read(len(MAGIC))!=MAGIC:raise ValueError('bad known delta magic')
      n,=struct.unpack('>I',gz.read(4))
      if not 0<n<=8192:raise ValueError('bad known delta header size')
      h=json.loads(gz.read(n))
    if (h['base_sha256'],h['output_sha256'])!=(r['input_sha256'],r['output_sha256']):raise ValueError('bad known delta link')
    path=a.out/f"v{r['version']}.delta.gz"
    if not path.exists():
     staging.seek(0)
     with path.open('xb') as f:shutil.copyfileobj(staging,f,2**20)
    else:
     with path.open('rb') as f:
      if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError('refuse to overwrite nonmatching file')
    have[r['version']]=path
routes=[]
for row in chain:
 if row['version']<=a.from_version:continue
 routes.append(dict(row, state='present' if row['version'] in have else 'missing'))
if not routes or routes[0]['from_version']!=a.from_version:raise ValueError('starting version is not a recorded checkpoint')
if all(r['state']=='present' for r in routes):
 txt=''.join(f"{have[r['version']].resolve()} {r['delta_sha256']} {r['output_sha256']}\n" for r in routes)
 (a.out/'replay.tsv').write_text(txt)
print(json.dumps({'from_version':a.from_version,'to_version':chain[-1]['version'],'can_replay_from_requested_version':all(r['state']=='present' for r in routes),'routes':routes},sort_keys=True))
