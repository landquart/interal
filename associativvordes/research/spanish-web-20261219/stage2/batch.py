from stream import *
import multiprocessing as mp,time,subprocess
def work(src):
 while not Path(src+'.clean.zst').exists():time.sleep(2)
 token=re.compile(r'[^\W_]+')
 with z.open(src+'.tokens.zst','wb',cctx=z.ZstdCompressor(level=1)) as f:
  for r in read(src+'.clean.zst'):
   s=' '.join(token.findall(r['text'].lower())).encode()
   f.write(hashlib.sha256(s).hexdigest().encode()+b' '+s+b'\n')
 print(src,flush=True,file=sys.stderr)
 return src
if __name__=='__main__':
 with mp.Pool(6) as pool:
  for src in pool.imap(work,sources('full')):
   subprocess.run(['zstdcat',src+'.tokens.zst'],stdout=sys.stdout.buffer,check=True)
