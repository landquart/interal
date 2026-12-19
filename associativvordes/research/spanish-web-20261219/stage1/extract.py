from read import *
import tldextract,re,zstandard as z
ext=tldextract.TLDExtract(suffix_list_urls=(),cache_dir=None,include_psl_private_domains=True)
words=re.compile(r'[^\W\d_]+',re.UNICODE)
def save(i):
 p=Path(f's{i}.zst')
 if p.exists():return
 while not Path(f'm{i}').exists():time.sleep(2)
 for _,a,b,name in chunks(i):
  while not Path(name).exists() or Path(name).stat().st_size!=b-a:time.sleep(2)
 with z.open(str(p)+'.tmp','wt',encoding='utf8',cctx=z.ZstdCompressor(level=3)) as out:
  for loc,r in docs(i):
   assert r.pop('language')=='spa'
   r['date']=str(r['date']);r['loc']=loc
   e=ext(r['url']);r['domain']=e.top_domain_under_public_suffix or e.fqdn
   r['tld']=e.suffix.split('.')[-1].lower()
   r['words']=len(words.findall(r['text']))
   r['hash']=hashlib.sha256(r['text'].encode()).hexdigest()
   print(json.dumps(r,ensure_ascii=False,separators=(',',':')),file=out)
 os.replace(str(p)+'.tmp',p);print(i,flush=True)
if __name__=='__main__':
 import multiprocessing as mp
 with mp.Pool(4) as pool:pool.map(save,ids,chunksize=1)
