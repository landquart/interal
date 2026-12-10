"""One audited English unigram pass per source, without assumptions about BNC."""
import collections,gzip,json,re,sys,unicodedata
from concurrent.futures import ProcessPoolExecutor
from decimal import ROUND_CEILING,ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent),str(here.parent/'d190-ven-native-envelope')]
from apply_bounds import J,need,sha,count_ipm,quant,recalc,RANKS,documented
from read_public_7z import member_bytes
SPECS=json.loads((here/'specs.json').read_text())
FLAT={k:p for m in SPECS.values() for k,p in m.items()}
PAT=re.compile('|'.join(f'(?:{p})' for p in set(FLAT.values())))
REG={k:re.compile(v) for k,v in FLAT.items()}
WEB='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
WEB_H='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
WEB_B='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'
WEB_D=1774340186
LOOK='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
SUB={
 2016:('e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',
       '188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',534751689,955213,922718,
       '6d2a32172ebccfca2bd54a1d7ad110d1aa864a5e3ef9aed45398e4c97f521e14'),
 2018:('f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50',
       '7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',690871569,1656996,1048818,
       '3847f8cffbfd93dd1b210138f1605109925d29f731163f2e13c3ef24933bf2bb')}
def sub_id(y):
 return f'en/hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
def normal(s):
 a=s.casefold()
 return a if a.isascii() and a.isalpha() else ''.join(c for c in unicodedata.normalize('NFKD',a) if c.isascii() and c.isalpha())
def keys(s):
 return [k for k,p in REG.items() if p.search(s)] if PAT.search(s) else []
def list_obs(approved,s,digest):
 need(sha(approved/s)==digest,'approved list SHA')
 obs={k:[] for k in FLAT}
 for rank,r in json.loads((approved/s).read_text()).items():
  for w,f in r.items():
   for k in keys(normal(w)):obs[k].append([int(rank),w,f])
 return obs
def web_replay(web,approved):
 need(sha(web)==WEB_H,'original ukWaC SHA')
 d=sha256(); leftover=b'';rows=mass=0
 obs={k:[] for k in FLAT}
 for chunk in member_bytes(web):
  d.update(chunk);spl=(leftover+chunk).split(b'\n');leftover=spl.pop()
  for line in spl:
   a,b=line.rstrip(b'\r').split(b'\t',1); rows+=1; q=int(a); mass+=q; w=b.decode('latin1')
   for k in keys(normal(w)):obs[k].append([rows,w,q])
 need(not leftover.strip() and (rows,mass,d.hexdigest())==(10938989,2128165157,WEB_B),'whole original web census')
 h='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
 return dict(source=WEB,sha256=WEB_H,body_sha256=WEB_B,denominator=WEB_D,rows=rows,count_mass=mass,
             approved_sha256=h,observations=obs,cleaned=list_obs(approved,WEB,h))
def subtitle_replay(y,raw,wheel,approved):
 h,orig,den,lines,uniq,out_hash=SUB[y]; need(sha(raw)==orig,'original subtitle SHA')
 with ZipFile(wheel) as f:l=f.read('spacy_lookups_data/data/en_lemma_lookup.json.gz')
 need(sha256(l).hexdigest()==LOOK,'historic English lookup SHA')
 table=json.loads(gzip.decompress(l))
 obs={k:[] for k in FLAT}; totals=collections.Counter(); mass=0
 def valid(w):return len(w)<=45 and w.isalpha()
 with raw.open(encoding='utf-8',errors='ignore') as f:
  for i,s in enumerate(f,1):
   w,q=s.rstrip().rsplit(maxsplit=1);w=w.lower().strip();q=int(q)
   if not valid(w):continue
   v=table.get(w) or w;v=(v[0] if v else w) if isinstance(v,(list,tuple)) else v
   v=str(v).lower().strip()
   if not valid(v):v=w
   totals[v]+=q;mass+=q
   for k in set(keys(normal(w)))|set(keys(normal(v))):obs[k].append([i,w,v,q])
 d=sha256(b'{')
 for j,(w,q) in enumerate(sorted(totals.items(),key=lambda m:(-m[1],m[0])),1):
  d.update(((',' if j>1 else '')+J(str(j))+':'+J({w:quant(count_ipm(q,mass),ROUND_HALF_UP)})).encode())
 d.update(b'}')
 need((i,mass,len(totals),d.hexdigest())==(lines,den,uniq,out_hash),'byte-identical historic English subtitle headword output')
 s=sub_id(y)
 return dict(source=s,sha256=orig,approved_sha256=h,lookup_sha256=LOOK,historical_output_sha256=out_hash,unique_heads=uniq,
             denominator=mass,rows=i,observations=obs,cleaned=list_obs(approved,s,h))
if __name__=='__main__':
 web,r16,r18,wheel,approved,out=map(Path,sys.argv[1:])
 with ProcessPoolExecutor(3) as e:
  tasks=[e.submit(web_replay,web,approved),e.submit(subtitle_replay,2016,r16,wheel,approved),e.submit(subtitle_replay,2018,r18,wheel,approved)]
  rows=[f.result() for f in tasks]
 out.write_text(J(rows)+'\n')
 print([(x['source'],x['rows'],sum(map(len,x['observations'].values()))) for x in rows])
