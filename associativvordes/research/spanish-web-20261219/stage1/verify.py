from select_es import *
seen=set();hashes=set();sites=Counter();n=pilot=0
def verify(part):
 global n,pilot
 p=f'../Interal_ES_Web_{part}.jsonl.zst'
 while not Path(p).exists():time.sleep(2)
 for r in rows(p):
  assert r['id'] not in seen and r['hash'] not in hashes
  assert hashlib.sha256(r['text'].encode()).hexdigest()==r['hash']
  w=sum(1 for _ in words.finditer(r['text']))
  assert w==r['words']
  seen.add(r['id']);hashes.add(r['hash']);n+=w;pilot+=r['pilot']*w;sites[r['site']]+=w
 print(part,n,pilot,len(seen),flush=True)
for part in (1,2):verify(part)
s=json.load(open('summary.json'))
assert (n,pilot,len(seen),len(sites))==(s['words'],s['pilot'],s['documents'],s['sites'])
assert max(sites.values())<=s['cap']
print('OK')
