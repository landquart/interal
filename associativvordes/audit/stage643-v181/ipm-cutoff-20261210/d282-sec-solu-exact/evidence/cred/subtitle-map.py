"""Reproduce approved exact EN subtitle target lemma integer and simultaneous original spelling containment."""
import json,re,hashlib,gzip,sys
from pathlib import Path
src,lookup,app=map(Path,sys.argv[1:]);targets={'incredibly'}
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert H(lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt')); 
bad=set("0123456789._/@\\|=+*#[]{}<>~^`$%&;:,!?()\"“”«»")
def valid(w):return len(w)<=45 and w.isalpha() and not any(x in bad for x in w)
pins={'2016':(534751689,'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800','e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',955213),'2018':(690871569,'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506','f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50',1656996)}
out={}
for y,(D,xh,ah,n) in pins.items():
 p=src/(y+'.txt');q=app/f'hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json';assert H(p)==xh and H(q)==ah
 o={k:[] for k in targets};mass=0
 with p.open('rb') as f:
  for i,r in enumerate(f,1):
   w,k=r.decode('utf8').strip().rsplit(' ',1);k=int(k);w=w.lower().strip()
   if not valid(w):continue
   v=(look.get(w) or w).lower().strip()
   if not valid(v):v=w
   mass+=k
   if v in targets:o[v].append([i,w,k,hashlib.sha256(r).hexdigest()])
 approved={a:v for g in json.loads(q.read_text()).values() for a,v in g.items() if a in targets}
 out[y]={'denominator':D,'producer_valid_mass':mass,'original_raw_sha':xh,'approved_sha':ah,'count_rows':i,'targets':
  {k:{'contributors':v,'approved_ipm':approved[k],'rounded_match_approved':round(sum(z[2] for z in v)*1000000/D,6)==approved[k],
      'literal_overlap':sum(z[2] for z in v if z[1]==k)} for k,v in sorted(o.items())}}
 assert i==n
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
