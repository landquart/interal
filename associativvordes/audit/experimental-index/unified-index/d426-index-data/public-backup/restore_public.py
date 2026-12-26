"""Join and verify repo-native backup parts without network. Can write only to a new destination."""
from pathlib import Path
import hashlib,zipfile,json,sys,tempfile,shutil
def main(src,out):
 src,out=Path(src),Path(out);m=json.loads((src/'manifest.json').read_bytes());out.mkdir(parents=True,exist_ok=True)
 if any((out/n).exists() for n in m['files']):raise FileExistsError('destination already contains backup files; choose an empty directory')
 with tempfile.TemporaryFile() as b:
  h=hashlib.sha256()
  for x in m['parts']:
   data=(src/x['file']).read_bytes()
   assert len(data)==x['bytes'] and hashlib.sha256(data).hexdigest()==x['sha256'];h.update(data);b.write(data)
  assert h.hexdigest()==m['zip_sha256'];b.seek(0)
  with zipfile.ZipFile(b) as z:
   assert set(z.namelist())==set(m['files'])
   for n,s in m['files'].items():
    assert Path(n).name==n;data=z.read(n);assert hashlib.sha256(data).hexdigest()==s
    with (out/n).open('xb') as f:f.write(data)
 print('verified',m['files']['project-index.sqlite'])
if __name__=='__main__':main(*sys.argv[1:])
