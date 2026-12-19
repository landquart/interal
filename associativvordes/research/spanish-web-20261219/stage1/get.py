import json,requests,os,time,concurrent.futures as cf,hashlib
from pathlib import Path
src=json.load(open('train.json'))
rev=json.load(open('rev.json'))['sha']
def get(i,a,b,name):
 p=Path(name)
 if p.exists() and p.stat().st_size==b-a:return
 for attempt in range(4):
  try:
   u='https://huggingface.co/datasets/HuggingFaceFW/fineweb-2/resolve/'+rev+'/'+src[i]['path']
   r=requests.get(u,headers={'Range':f'bytes={a}-{b-1}'},timeout=65)
   assert r.status_code==206 and len(r.content)==b-a and r.headers['Content-Range']==f"bytes {a}-{b-1}/{src[i]['size']}",(r.status_code,len(r.content),r.headers.get('Content-Range'))
   p.write_bytes(r.content);return
  except Exception as e:print(i,str(e)[:80],flush=True);time.sleep(2**attempt)
 raise RuntimeError(i)
def foot(i):
 b=src[i]['size'];get(i,b-1048576,b,f'f{i}')
if __name__=='__main__':
 with cf.ThreadPoolExecutor(12) as ex:list(ex.map(foot,range(len(src))))
