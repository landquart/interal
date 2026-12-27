import json,urllib.request,time,sqlite3,hashlib,concurrent.futures,unicodedata
from pathlib import Path
U='https://raw.githubusercontent.com/landquart/interal/9b23542e2db49608bfc11ff228ce6d188b0a6986/associativvordes/audit/experimental-index/unified-index/d426-index-data/snapshot/search-index/'
DB=sqlite3.connect('restored/project-index.sqlite');M=json.load(open('search-manifest.json'));CACHE=Path('search-cache');CACHE.mkdir(exist_ok=True)
def fnv(s):
 h=2166136261
 for n in map(ord,s):h=((h^n)*16777619)&0xffffffff
 return f'{h%128:02x}'
def read(f,expected=None):
 p=CACHE/f.replace('/','_')
 if not p.exists():
  for i in range(4):
   try:b=urllib.request.urlopen(U+f,timeout=40).read();json.loads(b);p.write_bytes(b);break
   except Exception:
    if i==3:raise
    time.sleep(2**i)
 b=p.read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 if expected is not None:assert sha==expected,(f,sha,expected)
 return json.loads(b),sha

def posting(l,k):
 path=f'{l}/postings/3/{fnv(k)}.json';data,sha=read(path); a=data.get(k,[]);out=set();s=0
 for d in a:s+=d;out.add(s)
 return out

def locate(l,w,roman=None):
 w=unicodedata.normalize('NFC',w.lower());key_word=roman or w;keys=[f'{i}:{key_word[i:i+3]}' for i in [0,len(key_word)//2,len(key_word)-3]]; sets=[posting(l,k) for k in keys];ids=set.intersection(*sets);print(l,w,keys,[len(x) for x in sets],len(ids),flush=True); results=[]
 for i in sorted(ids):
  p,n,h,first=DB.execute('select path,n,git_blob,first_id from search_block where language=? and first_id<=? order by first_id desc limit 1',(l,i)).fetchone();j,got=read(p,h);v=j['entries'][i-first];
  if v[0]==w:results.append((l,w,i,p,got))
 return results
if __name__=='__main__':
 out=[]
 for l,w,roman in [('de','definierbar',None),('de','undefinierbar',None),('ru','инвестирование','investirovanie'),('ru','проинвестировать','proinvestirovat')]:out+=locate(l,w,roman)
 print(json.dumps(out,ensure_ascii=False));Path('r15-search-addresses.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
