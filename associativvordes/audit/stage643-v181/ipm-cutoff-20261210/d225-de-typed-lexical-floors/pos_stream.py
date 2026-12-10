"""Stream the original whole dlex v2 POS member via exact checked HTTP ranges."""
import collections,concurrent.futures,hashlib,json,re,subprocess,sys,tempfile,zlib
from pathlib import Path
BYTES=1152644718
BEGIN=12722738
TOTAL=2164015221
H='af283aec1c8c7e2953e4db389d014dfd438211ed7216bd8cfb58ad6b547fae37'
URL='https://zenodo.org/records/15264903/files/dlex.zip?download=1'
words={'Direktive','direktive','Transporteur','transporteur','Rekonstruktion','rekonstruktion','Reflex','reflex','Reflektor','reflektor','Attraktion','attraktion','korrektiv','Korrektiv','Container','container','kontinent','Kontinent'}
enc={x.encode() for x in words}
def fetch(i,a,b):
 with tempfile.NamedTemporaryFile() as x:
  cmd=['curl','-fsSL','--max-time','90','--retry','3','-D',x.name,'-H',f'Range: bytes={a}-{b}',f'{URL}&rangePosRecover222={i}:{a}']
  p=subprocess.run(cmd,capture_output=True,check=True)
  hh=Path(x.name).read_text();cq=re.findall(r'content-range: bytes (\d+)-(\d+)/(\d+)',hh,re.I)
  if not cq or tuple(map(int,cq[-1]))!=(a,b,TOTAL) or len(p.stdout)!=b-a+1:raise RuntimeError(hh)
  return p.stdout
step=28000000
ranges=[(i,a,min(BEGIN+BYTES-1,a+step-1)) for i,a in enumerate(range(BEGIN,BEGIN+BYTES,step))]
h=hashlib.sha256();crc=n=i=0;z=zlib.decompressobj(-15);tail=b'';records=collections.defaultdict(list)
def line(y):
 global i
 i+=1
 if i==1:
  print(y[:250],file=sys.stderr,flush=True);return
 row=y.split(b'\t',9)
 if len(row)>8 and row[3] in enc:
  records[row[3].decode()].append([i,row[0].decode(),row[2].decode(),int(row[7]),row[8].decode(),hashlib.sha256(y+b'\n').hexdigest()])
def consume(b):
 global tail,crc,n
 n+=len(b);h.update(b);crc=zlib.crc32(b,crc)
 parts=(tail+b).split(b'\n');tail=parts.pop()
 for y in parts:line(y)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 pending={i:pool.submit(fetch,*r) for i,r in enumerate(ranges[:5])}
 for k in range(len(ranges)):
  dat=pending.pop(k).result()
  if k+5<len(ranges):pending[k+5]=pool.submit(fetch,*ranges[k+5])
  for j in range(0,len(dat),2**20): consume(z.decompress(dat[j:j+2**20]))
  print(k,len(ranges),i, len(records.get('Direktive',[])),flush=True,file=sys.stderr)
consume(z.flush())
if tail:line(tail)
assert z.eof and n==4582863509 and crc==0x4a166c25 and i==2732349 and h.hexdigest()==H,(z.eof,n,hex(crc),i,h.hexdigest())
print(json.dumps(dict(records=records,sha256=H,bytes=n,rows=i,crc32=hex(crc),source=URL),ensure_ascii=False,indent=2,sort_keys=True))
