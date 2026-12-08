"""One read-only scan of the locked original archive for the remaining English lemmas.
No original text is written, only aggregate counts, doc IDs, source checks and lexical limits.
"""
import collections,gzip,hashlib,html,json,re
from pathlib import Path
from zipfile import ZipFile
from decimal import Decimal
R=Path('/workspace/scratch/61b362d85208')
A=R/'interal643-recovery-input/bnc-agent'
P=R/'interal641/repo/associativvordes/frequency lists'
L=R/'interal643-recovery-input/Interal_643_automatic_frequency/source-lock.json'
H=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
X='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
Y='5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e'
Q=Path('queue.gz')
assert H(Q)=='099af8b36d494e81b8c7692af36b03757534b817a6269a240423ab5e8dcba328'
assert H(A/'edition.zip')==X and H(A/'bnc-clean2.num')==Y
T={v['reference'].split('\t')[0] for v in map(json.loads,gzip.open(Q,'rt'))}|{'seroconvert','convert'}
source={}
for e in json.load(open(L))['sources']:
 if e['language']!='en':continue
 f=P/e['id'];assert H(f)==e['sha256']
 d=json.load(f.open(),parse_float=Decimal)
 a={w:str(d0[w]) for d0 in d.values() for w in T & d0.keys()}
 source[e['id']]=dict(sha256=e['sha256'],category=e['category'],coverage=e['coverage'],cutoff_IPM=e['cutoffIpm'],values=a)
docs=collections.defaultdict(collections.Counter)
cnt=collections.defaultdict(collections.Counter)
sur=collections.Counter();orig=collections.defaultdict(collections.Counter)
forms=re.compile(rb'<w\b[^>]*\bhw="(' + b'|'.join(re.escape(s.encode()) for s in sorted(T)) + rb')"[^>]*>[^<]*</w>',re.I)
attr=re.compile(rb'([a-zA-Z5]+)="([^"]*)"')
surface=re.compile(rb'<w\b[^>]*>(' + b'|'.join(re.escape(s.encode()) for s in sorted(T)) + rb')\s*</w>',re.I)
fast = tuple(f'hw="{s}"'.encode() for s in T) + tuple(f'>{s}'.encode() for s in T)
with ZipFile(A/'edition.zip') as z:
 files=sorted(x for x in z.namelist() if re.fullmatch(r'download/Texts/[^/]+/[^/]+/[^/]+\.xml',x))
 assert len(files)==4049
 for p in files:
  content=z.read(p)
  low=content.lower()
  if not any(w in low for w in fast):continue
  for m in forms.finditer(content):
   w=m[1].decode().casefold();a={k.decode():v.decode() for k,v in attr.findall(m[0].split(b'>',1)[0])}
   tag=a.get('pos','UNSET');c5=a.get('c5','UNSET')
   cnt[w][tag]+=1;orig[w][c5]+=1;docs[w][p.rsplit('/',1)[1][:-4]]+=1
  for m in surface.finditer(content):sur[m[1].decode().casefold()]+=1
legacy={}
for n,line in enumerate((A/'bnc-clean2.num').read_text().splitlines(),1):
 p=line.split('\t')
 if p[0].casefold() in T and len(p)==5:legacy[p[0]]=dict(line=n,raw_count=int(p[1]))
receipt=dict(published_xml_sha256=X,older_sharoff_surface_sha256=Y,original_documents=len(files),queue_sha256=H(Q),approved_sources=source, source_lock_sha256=H(L), assumptions='XML tagged and legacy spelling data are separate; zeros in one source do not supply coverage for others; candidate IPM and F not changed.',rows={w:dict(pos=dict(cnt[w]),c5=dict(orig[w]),document_hits=dict(docs[w]),surface=sur[w],legacy=legacy.get(w)) for w in sorted(T)})
Path('diag/bnc-exact.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
for w,row in receipt['rows'].items():print(w,row['pos'],row['surface'],row['legacy'],[(k.split('/')[1].split('.')[0],a['values'].get(w)) for k,a in source.items() if w in a['values']])
