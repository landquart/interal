#!/usr/bin/env python3
"""D191/D193/D195 excluded German subtitle prefilter audit; no split-alias or POS claim."""
import hashlib,json,math,re,sys,unicodedata
from pathlib import Path
p=Path(sys.argv[1])
pins={'de-hermit.raw':'a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc','d191-de-recorded-native/proof.json':'0dd1c93a9b966ef8da0c4d7840df95e939579e7439b9a387ee546331c5ad797f','d193-de-native-wide/proof.json':'352bd4e66985390a62bc1e5413485d1d6108ae3a8df1116e619bdfe1b53ef129','d195-de-retained-native/proof.json':'d12f490e70716f684fb4f6955336372545c9de020c0a64a3868d2df379e2af62'}
def need(x,msg):
 if not x:raise ValueError(msg)
for k,h in pins.items():
 with (p/k).open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==h,k)
db={i:json.loads((p/k).read_text()) for i,k in zip((191,193,195),list(pins)[1:])}
src={i:z.get('native',z.get('native_source'))['targets'] for i,z in db.items()}
runs={i:{k:re.compile(v['stable_pattern']) for k,v in z.items()} for i,z in src.items()}
allr=re.compile('|'.join(f'(?:{r.pattern})' for r in {x for z in runs.values() for x in z.values()}))
loci={i:{k:[] for k in z} for i,z in src.items()}
mass=eligible=0
for n,x in enumerate((p/'de-hermit.raw').open(encoding='utf8',errors='ignore'),1):
 w,q=x.strip().rsplit(maxsplit=1);w=w.lower().strip();q=int(q);mass+=q
 if w.isalpha() and len(w)<=45:
  eligible+=q;continue
 d=unicodedata.normalize('NFKD',w.casefold())
 vs=set(re.findall('[a-z]+',d))|{''.join(c for c in d if c.isascii() and c.isalpha())}; hits=set()
 for v in vs:
  if allr.search(v):hits.add(v)
 if hits:
  for i,a in runs.items():
   for k,r in a.items():
    if any(r.search(v) for v in hits):loci[i][k].append([n,w,q])
need((n,mass,eligible)==(1157685,156169536,155349177),'raw/filtered census')
def score(x):return min(100,100*math.log10(1+x)/math.log10(301))
def head(ref):return ref.replace(chr(92)+'t',chr(9)).split(chr(9),1)[0].casefold()
caps={}
for i,a in src.items():
 caps[i]={}
 for k,z in a.items():
  g={s.split('/')[1].split('.')[0]:v for s,v in z['upper'].items()}
  pad=math.ceil(sum(v[-1] for v in loci[i][k])*1e12/eligible)/1e6
  subtitle=next(v for s,v in z['upper'].items() if 'hermit' in s)
  web=next(v for s,v in z['upper'].items() if 'sorted' in s)
  caps[i][k]=dict(added_subtitle_upper_IPM=pad,new_F_upper=(100+score(subtitle+pad)+score(web))/3,old_F_upper=(100+score(subtitle)+score(web))/3)
rows=[]
for i,d in db.items():
 for r in d['models']:
  if 'archive_all_caps' in r:
   e=[(z['edge'],z['maximum_F'] if z['kind']=='native_recorded_spelling_upper' else None) for z in r['archive_all_caps']]
   old=r['maximum_possible_F']
  else:
   e=[(z,r['candidate_native_uppers'].get(z[1])) for z in r['original_competitors']]
   old=r['effective_max']
  y=[]
  for z,f in e:
   k=head(z[1])
   if f is not None:
    need(abs(caps[i][k]['old_F_upper']-f)<1e-10,'pinned old native cap not reproduced')
   y.append((z[1],z[-1] if f is None else caps[i][k]['new_F_upper']))
  up=max(old,max((b for _,b in y)))
  rows.append(dict(revision=i,model=r['model'],rank_table=r['rank_table'],new_competitor_max=up,prior_competitor_max=old,representative_lower=r['F'][0],strict=up<r['F'][0],effective_rivals=y))
print(json.dumps(dict(input_proof_sha256=pins,raw_rows=n,raw_mass=mass,locked_denominator=eligible,
 scope='exact published spelling-pattern caps plus excluded raw, no new model, admission or split-alias claims',
 global_certified=False,excluded_loci=loci,effective_caps=caps,ranks=rows,
 failed=sorted({r['model'] for r in rows if not r['strict']})),sort_keys=True,ensure_ascii=False,indent=2))
