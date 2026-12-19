from common import *
import multiprocessing as mp
def check(i):
 raw={r['id']:(r['hash'],r['words']) for r in read(inputfile(i))}
 seen=set();hs=set();n=0;words=0;pilot=0
 token=re.compile(r'[^\W\d_]+')
 docs=iter(read(f'../Interal_ES_Clean_{i}.jsonl.zst'))
 for id,status,w,m,rm in read(f'log{i}.zst'):
  h,ow=raw.pop(id);assert ow==w
  if status!='keep':assert not m;continue
  r=next(docs);assert id==r['id'] and h==r['raw_hash']
  assert hashlib.sha256(r['text'].encode()).hexdigest()==r['hash']
  assert m==r['words']==len(token.findall(r['text']))
  assert r['cld'][0] in ('es','un')
  hs.add(r['hash']);seen.add(id);words+=m;n+=1;pilot+=r['pilot']*m
 assert not raw and next(docs,None) is None
 return seen,hs,n,words,pilot
if __name__=='__main__':
 with mp.Pool(2) as pool:a,b=pool.map(check,[1,2])
 s=json.load(open('summary.json'))
 assert len(a[0]|b[0])==len(a[1]|b[1])==a[2]+b[2]==s['documents']['keep']
 assert a[3]+b[3]==s['words']['keep'] and a[4]+b[4]==s['pilot_words']
 print('OK',a[2:],b[2:])
