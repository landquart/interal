from pathlib import Path
import json,urllib.request,hashlib,concurrent.futures,zipfile
base=Path('/workspace/scratch/61b362d85208/interal641/repo/data/morphology-evidence/sources/locks')
a=[x for l in ['deu','fra','spa','ita','rus'] for x in json.loads((base/f'morphynet-{l}.json').read_bytes())['artifacts'] if x['format']=='morphynet_inflection']
def f(x):
 p=Path('/tmp/r28-'+x['path'].split('/')[-1])
 if not p.exists():
  with urllib.request.urlopen(x['url'],timeout=35) as r: data=r.read(x['bytes']+1)
  assert len(data)==x['bytes'] and hashlib.sha256(data).hexdigest()==x['sha256'];p.write_bytes(data)
 assert p.stat().st_size==x['bytes'] and hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==x['sha256']
 print(x['language'],p.name,p.stat().st_size,flush=True)
 if p.suffix=='.zip':print(zipfile.ZipFile(p).namelist(),flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as e:list(e.map(f,a))
