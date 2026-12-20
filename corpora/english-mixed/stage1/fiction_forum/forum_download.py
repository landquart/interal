#!/usr/bin/env python3
from pathlib import Path
import concurrent.futures, subprocess, hashlib, json
p=Path(__file__).resolve().parent
SITES="""cooking coffee gardening outdoors bicycles travel diy woodworking crafts parenting pets music literature movies scifi history worldbuilding photography sports money health academia english workplace aviation law boardgames""".split()
BASE='https://archive.org/download/stackexchange'
def dl(s):
 url=f'{BASE}/{s}.stackexchange.com.7z'; tmp=p/f'{s}.7z.part'; dst=p/f'{s}.7z'
 if dst.exists():return s,'cached',dst.stat().st_size
 r=subprocess.run(['curl','-fsSL','--connect-timeout','20','--max-time','165','--retry','1','--retry-delay','2','--max-filesize','450000000',url,'-o',str(tmp)],capture_output=True)
 if r.returncode:return s,'error',r.stderr.decode().strip()
 with tmp.open('rb') as f:
  if f.read(6)!=b"7z\xbc\xaf'\x1c":return s,'badmagic',tmp.stat().st_size
 tmp.rename(dst)
 return s,'ok',dst.stat().st_size
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as exe:
  todo=[exe.submit(dl,s) for s in SITES]
  for fut in concurrent.futures.as_completed(todo):
   print(*fut.result(),flush=True)
