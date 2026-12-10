"""Reconcile exact case-sensitive lem.tsv counts against original dlexDB release."""
import hashlib,io,json,re,struct,subprocess,tempfile,zlib,sys
from pathlib import Path
src='https://zenodo.org/records/15264903/files/dlex.zip?download=1&lem=true'
a,b=193373,12716000
with tempfile.NamedTemporaryFile() as x:
 p=subprocess.run(['curl','-fsSL','--max-time','90','--retry','2','-D',x.name,'-H',f'Range: bytes={a}-{b}',src],capture_output=True,check=True)
 h=Path(x.name).read_text();cq=re.findall(r'content-range: bytes (\d+)-(\d+)/(\d+)',h,re.I)
 assert tuple(map(int,cq[-1]))==(a,b,2164015221)
data=p.stdout
sig,_,flags,meth,_,_,crc,clen,size,nn,ex=struct.unpack('<4s5H3I2H',data[:30]);assert (sig,flags,meth,crc,clen,size)==(b'PK\x03\x04',0,8,0xe7b13cf0,12522065,139625093)
assert data[30:30+nn]==b'dlex/data/lem.tsv'
raw=zlib.decompress(data[30+nn+ex:30+nn+ex+clen],-15)
sha=hashlib.sha256(raw).hexdigest();assert sha=='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
selectors=Path(sys.argv[1]); seen={}; heads={x.casefold() for x in json.loads(selectors.read_bytes())['words']}
for i,line in enumerate(io.BytesIO(raw),1):
 x=line.split(b'\t',4)
 if i==1:
  print(x,file=sys.stderr);continue
 w=x[0].decode()
 if w.casefold() in heads:
  seen[w]=dict(line=i,count=int(x[2]),norm=x[3].decode(),row_sha256=hashlib.sha256(line).hexdigest())
assert i==1818746
print(json.dumps(dict(records=seen,sha256=sha,rows=i,selector_sha256=hashlib.sha256(selectors.read_bytes()).hexdigest()),ensure_ascii=False,indent=2,sort_keys=True))
