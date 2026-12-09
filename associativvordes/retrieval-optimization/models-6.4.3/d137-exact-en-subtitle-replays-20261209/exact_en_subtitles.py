import csv,gzip,hashlib,json,re,sys,unicodedata
from collections import Counter,defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
src,lookup,expected,log,o=map(Path,sys.argv[1:])
lex=json.loads(gzip.decompress(lookup.read_bytes()));initial=Counter()
def valid(w):return len(w)<=45 and w.isalpha()
for rows,line in enumerate(src.open(encoding='utf-8',errors='ignore'),1):
 w,n=line.rstrip().rsplit(maxsplit=1);w=w.lower().strip()
 if not valid(w):continue
 q=lex.get(w) or w
 if isinstance(q,(list,tuple)):q=q[0] if q else w
 q=str(q).lower().strip()
 if not valid(q):q=w
 initial[q]+=int(n)
d=sum(initial.values());ipm=lambda n:(D(n)*D(10**6)/D(d)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
alphabet=re.compile(r'[a-z]+\Z')
removed={r['normalized_token']: D(r['ipm']) for r in csv.DictReader(log.open(),delimiter='\t')}
normalized=defaultdict(D)
for w,n in initial.items():
 k=''.join(unicodedata.normalize('NFKC',ch) if ('\ufb00'<=ch<='\ufb06' or '\uff01'<=ch<='\uff5e' or ch in '\u0132\u0133\u01f1\u01f2\u01f3\u207f') else ch for ch in w)
 if alphabet.fullmatch(k):normalized[k]+=ipm(n)
matches=sum(normalized.get(w)==p for w,p in removed.items())
final={w:p for w,p in normalized.items() if w not in removed and not re.search(r'(.)\1{4}',w) and (len(w)<=15 or re.search('[aeiouy]',w))}
assert matches==len(removed)
def sha(f):
 with f.open('rb') as p:return hashlib.file_digest(p,'sha256').hexdigest()
pins={k:sha(f) for k,f in [('original',src),('lookup',lookup),('approved',expected),('historic_exclusion_ledger',log)]}
expected_raw={2016:'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',2018:'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506'}
expected_app={2016:'e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',2018:'f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50'}
expected_log={2016:'ca36f2002bbf00550de4b5330e508fc1e654bb8d763396404a51315e502017c4',2018:'25f5cb2f7ff3dacf00ebc344d80dfedd45d040f058f20965fd71852415f3a14b'}
year,=[yr for yr,v in expected_raw.items() if v==pins['original']]
assert pins['approved']==expected_app[year] and pins['historic_exclusion_ledger']==expected_log[year] and pins['lookup']=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
assert (rows,d,len(final))=={2016:(955213,534751689,868446),2018:(1656996,690871569,990949)}[year],(rows,d,len(final))
ranked=sorted(final.items(),key=lambda z:(-z[1],z[0]))
fresh=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {p:.6f}\n  }}' for i,(w,p) in enumerate(ranked,1))+'\n}\n').encode()
assert fresh==expected.read_bytes()
r={'schema':'stage643-en-hermit-v8-fully-replayed/1','year':year,'pins':pins,'raw_rows':rows,'original_denominator':d,'approved_rows':len(final),'historical_exclusion_IPMs_verified':matches,'byte_parity_with_approved':True,'exact_lexeme_points_inferred':0}
o.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
