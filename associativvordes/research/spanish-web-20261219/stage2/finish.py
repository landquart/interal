from stream import *
import multiprocessing as mp,csv
def part(i):
 d=C();w=C();lang=C();pilot=C();region=C();domains=set();score=C()
 p=f'../Interal_ES_Clean_{i}.jsonl.zst'
 with writer(p+'.tmp') as out,writer(f'log{i}.zst') as log:
  for src in sources('full')[(i-1)*3:i*3]:
   records=iter(read(src+'.clean.zst'))
   idx=starts[src]
   for id,status,n,m,rm in read(src+'.audit.zst'):
    score.update(rm);w['initial']+=n;d['initial']+=1
    if status=='keep':
     r=next(records);assert r['id']==id and r['words']==m
     w['trimmed']+=n-m
     if idx in dropped:
      j,pid,over,a,b=dropped[idx]
      status='normalized_duplicate' if over<0 else 'near_duplicate'
      rm['match']=[ids[j],ids[pid],over,a,b]
      w[status]+=m
     else:
      lang[r['cld'][0]]+=1;domains.add(r['site'])
      region[r['tld']]+=m;pilot[r['pilot']]+=m
      put(out,r);w[status]+=m
     idx+=1
    else:w[status]+=n
    d[status]+=1
    put(log,[id,status,n,m if status=='keep' else 0,rm])
   assert next(records,None) is None
 assert w['initial']*2==sum(w.values()) and d['initial']*2==sum(d.values())
 os.replace(p+'.tmp',p)
 return d,w,lang,pilot,region,domains,score
if __name__=='__main__':
 dropped={};starts={};ids={}
 need=set()
 for line in open('pairs.tsv'):
  i,j,p,o,a,b=map(int,line.split());dropped[i]=(j,p,o,a,b);need.update([j,p])
  assert o<0 or (5*o>=4*(a+b-o) or 100*o>=94*a and 100*a>=65*b)
 assert not any(v[1] in dropped for v in dropped.values())
 n=0
 for src in sources('full'):
  starts[src]=n
  for id,status,*_ in read(src+'.audit.zst'):
   if status=='keep':
    if n in need:ids[n]=id
    n+=1
 assert n==int(open('nearlog').read().split()[0])
 with mp.get_context('fork').Pool(2) as pool:a,b=pool.map(part,[1,2])
 d,w,lang,pilot,region,sites,score=[x+y if isinstance(x,C) else x|y for x,y in zip(a,b)]
 assert d['initial']==520964 and w['initial']==264601448
 report=dict(documents=d,words=w,cld=lang,pilot_words=pilot[1],sites=len(sites),lines_or_matches=score)
 json.dump(report,open('summary.json','w'),indent=2,sort_keys=True)
 with open('zones.tsv','w') as f:
  print('tld\twords',file=f)
  for t,m in region.most_common():print(t,m,sep='\t',file=f)
 with open('outputs.sha256','w') as f:
  for p in ['../Interal_ES_Clean_1.jsonl.zst','../Interal_ES_Clean_2.jsonl.zst','log1.zst','log2.zst','pairs.tsv','summary.json','zones.tsv']:
   print(sha(p),'',p,file=f)
 print(report)
