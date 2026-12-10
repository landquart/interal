import hashlib,json,sys,re,collections,unicodedata
from pathlib import Path
from read_public_7z import member_bytes
src,clean=map(Path,sys.argv[1:]); raw=clean.read_bytes()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawsha=sha(src);appsha=hashlib.sha256(raw).hexdigest()
assert rawsha=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
assert appsha=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
DN=1774340186
converted={k:round(v*DN/1000000) for z in json.loads(raw).values() for k,v in z.items()}
keys={'bistability':r'bista?bilit','metastability':r'metasta?bilit','photostabilize':r'photo(?:s)?ta?bil[iy][sz]','bi':r'^bi$','meta':r'^meta$','photo':r'^photo$','stability':r'^stabilit(?:y|ies)$','stabilize':r'^stabili[sz](?:e|es|ed|ing)$'}
def n(s): return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
pats={k:re.compile(v) for k,v in keys.items()}; union=re.compile('|'.join(f'(?:{v})' for v in keys.values()))
rawhits=collections.defaultdict(list); cnt=collections.Counter(); mass=N=0; hh=hashlib.sha256();tail=b''
for chunk in member_bytes(src):
 hh.update(chunk); ls=(tail+chunk).split(b'\n');tail=ls.pop()
 for line in ls:
  a,w=line.removesuffix(b'\r').split(b'\t',1);N+=1;c=int(a);mass+=c
  enc=w.decode('latin1')
  try: dec=w.decode('utf8')
  except UnicodeDecodeError:
   try: dec=w.decode('cp1252')
   except UnicodeDecodeError: dec=enc
  s=enc.casefold()
  if s in converted:cnt[s]+=c
  spellings={n(s),n(dec),n(enc.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
  if any(union.search(k) for k in spellings):
   for k,v in pats.items():
    if any(v.search(w0) for w0 in spellings):rawhits[k].append([N,w.decode('latin1'),c,hashlib.sha256(line+b'\n').hexdigest()])
assert not tail and (N,mass,hh.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
o={}
for k,v in pats.items():
 crows=[[w,c] for w,c in converted.items() if v.search(n(w))]
 o[k]={'filter':keys[k],'raw_count':sum(x[2] for x in rawhits[k]),'raw_exact':rawhits[k],
       'approved_count':sum(c for w,c in crows),'approved_exact':crows}
ok=[k for k,v in converted.items() if cnt[k]==v]
print(json.dumps({'matched_approved_orthographic_counts':len(ok),'inferred_denominator':DN,'approved_rows':len(converted),
 'archive_SHA':rawsha,'approved_SHA':appsha,'body_SHA':hh.hexdigest(),'raw_total':mass,'raw_rows':N,'same_edition_requires_review':True,'targets':o},sort_keys=True,ensure_ascii=False,indent=2))
