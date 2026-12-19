from inventory import *
from urllib.parse import urlsplit
from collections import defaultdict
def site(r):
 d=r['domain'].lower()
 if re.fullmatch(r'(wordpress\.com|blogspot\..+|blogia\.com)',d):
  h=(urlsplit(r['url']).hostname or '').lower()
  if h.endswith('.'+d):return h[:-len(d)-1].split('.')[-1]+'.'+d
 return d
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,h,rows):
 with open(p+'.tsv','w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(h.split());w.writerows(rows)
def group(t):
 if t=='es':return 'ES'
 if t in 'ar bo cl co cr cu do ec sv gt hn mx ni pa py pe pr uy ve'.split():return 'LatAm'
 return 'other'
def genre(u):
 for k,pat in [('blog','blogspot|wordpress.com|/blog/|blogia.com'),('forum','foro[s]?\\.|/foro|forum|showthread|viewtopic'),('news','/noticias/|/news/|/actualidad/'),('shop','/producto[s]?/|/tienda/|/shop/|/catalogo/'),('education','\\.edu\\.|\\.edu/|/educacion/'),('government','\\.gob\\.|\\.gov\\.')]:
  if re.search(pat,u.lower()):return k
 return 'unclassified'
if __name__=='__main__':
 pool=[];raw=0
 for i in ids:
  for r in rows(f'a{i}.zst'):
   rank=hashlib.sha256(('interal-es-1/'+r['id']).encode()).digest()
   pool.append((rank,i,r['loc'][1],r['loc'][2],r['hash'],r['words'],site(r)));raw+=r['words']
 cap=raw//1000
 picked={};seen=set();hashes=set();sites=Counter();reject=Counter();n=0;pilot=0
 for rank,i,g,j,h,w,d in sorted(pool):
  reason='selected'
  if not d or not w:reason='invalid'
  elif rank in seen or h in hashes:reason='duplicate'
  elif sites[d]+w>cap:reason='site_limit'
  if reason!='selected':reject[reason]+=1;continue
  seen.add(rank);hashes.add(h);sites[d]+=w
  if n<10000000:pilot+=w
  picked[i,g,j]=int(n<10000000);n+=w
 del pool
 print(len(picked),raw,n,pilot,cap,reject,flush=True)
 counts=defaultdict(Counter);tot=defaultdict(Counter);parts=[]
 for part in (1,2):
  p=f'../Interal_ES_Web_{part}.jsonl.zst'
  with z.open(p+'.tmp','wt',encoding='utf8',cctx=z.ZstdCompressor(level=3)) as out:
   for i in ids[(part-1)*13:13 if part==1 else None]:
    for r in rows(f's{i}.zst'):
     k=tuple(r['loc'])
     if k not in picked:continue
     r['pilot']=picked.pop(k);r['site']=site(r);w=r['words']
     for dim,val in [('site',r['site']),('tld',r['tld']),('region',group(r['tld'])),('dump',r['dump']),('url_hint',genre(r['url'])),('pilot',str(r['pilot'])),('part',str(part))]:
      counts[dim][val]+=1;tot[dim][val]+=w
     print(json.dumps(r,ensure_ascii=False,separators=(',',':')),file=out)
  os.replace(p+'.tmp',p);parts.append((p,sha(p)));print(parts[-1],flush=True)
 assert not picked and sites==tot['site']
 write('stats','dimension key documents words percent',[(d,k,counts[d][k],w,round(100*w/n,5)) for d in tot for k,w in tot[d].most_common()])
 write('blocks','shard start end_exclusive block sha256',[(i,a,b,name,sha(name)) for i in ids for _,a,b,name in chunks(i)])
 with open('outputs.sha256','w') as f:
  for p,h in parts:print(h,'',p,file=f)
 summary=dict(revision=rev,files=len(ids),raw_words=raw,documents=len(seen),words=n,pilot=pilot,sites=len(sites),cap=cap,rejected=reject,dumps=len(tot['dump']),regions=tot['region'])
 print(summary);json.dump(summary,open('summary.json','w'),indent=2)
