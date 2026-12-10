"""Conservative united locked subtitle token upper envelopes for these exact heads and any single split."""
import collections,re,json,hashlib,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
src,adj=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x).hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
targets=('acquirability','acquirabilities','acquirable','acquirables','acquiry','acquiries','unacquire','unacquires','unacquired','unacquiring','inquiree','inquirees','enquiree','enquirees','inquirist','inquirists','enquirist','enquirists','inquisitional','acquisitional','reacquisition','reacquisitions','inquisitee','inquisitees','inquisitively')
joins={x:[(x[:i],x[i:]) for i in range(1,len(x))] for x in targets}
needed={w for zs in joins.values() for z in zs for w in z}
TOTAL={2016:(534751689,534751778,955213,'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800','e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',868446),
2018:(690871569,734777659,1656996,'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506','f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50',990949)}
out={}
for y,(den,mass,census,hs,ha,rows) in TOTAL.items():
 s=src/f'{y}.txt';file=f'hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json';a=adj/file
 assert H(s.read_bytes())==hs and H(a.read_bytes())==ha
 raw=collections.defaultdict(list); approved=collections.defaultdict(list); rawbase=[]; approvedbase=[]; counts=collections.Counter(); ac=collections.Counter(); tot=0
 with s.open('rb') as fp:
  for i,b in enumerate(fp,1):
   w,v=b.decode('utf-8').rstrip().rsplit(' ',1);v=int(v);tot+=v; w0=n(w)
   if w0 in needed:counts[w0]+=v
   if w0=='luminous':rawbase.append([i,w,v,H(b)])
   for x in targets:
    if x in w0:raw[x].append([i,w,v,H(b)])
 assert tot==mass and i==census
 inv=0; j=json.loads(a.read_bytes(),parse_float=D);assert len(j)==rows
 for rid,p in j.items():
  (w,v),=p.items();v=D(v);cnt=int((v*den/1000000).quantize(D('1')));inv+=int((D(cnt)*1000000/den).quantize(D('.000001'))==v); w0=n(w)
  if w0 in needed:ac[w0]+=cnt
  if w0=='luminous':approvedbase.append([rid,w,cnt,str(v)])
  for x in targets:
   if x in w0:approved[x].append([rid,w,cnt,str(v)])
 assert inv>rows*.99
 q={}
 for target,z in joins.items():
  rs=[[a,b,counts[a],counts[b],ac[a],ac[b]] for a,b in z]
  upper=sum(x[2] for x in raw[target])+sum(x[2] for x in approved[target])+sum(min(x+q,y+r) for _,_,x,y,q,r in rs)
  q[target]={'joined_raw':raw[target],'joined_approved':approved[target],'splits':rs,'physical_upper':upper,'upper_IPM':str((D(upper)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))}
 out[y]={'raw_sha':hs,'approved_sha':ha,'full_rows':i,'full_mass':tot,'denominator':den,'approved_rows':rows,'integer_agreement':inv,'targets':q,'luminous_exact_raw':rawbase,'luminous_exact_approved':approvedbase}
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
