"""Audit two exact current priority English spellings in independent sources without new IPM."""
import argparse,collections,concurrent.futures,gzip,hashlib,html,json,re,zipfile
from pathlib import Path
PINS={'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05','edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'}
T=('assigner','seroconvert')
surf=re.compile(rb'(?:\bassigners?\b|\bsero[- ]?convert(?:s|ed|ing)?\b)',re.I)
tags=re.compile(rb'<w\b(?P<attrs>[^>]*)>(?P<lit>[^<]*)</w>',re.I)
attr=re.compile(rb'([\w:]+)=(?:"([^"]*)"|\x27([^\x27]*)\x27)')
files=re.compile(r'^download/Texts/[^/]+/[^/]+/[A-Z0-9]{3}\.xml$')
def run(e,chunk):
 o=[]
 with zipfile.ZipFile(e)as z:
  for path in chunk:
   b=z.read(path)
   if not surf.search(b):continue
   for m in tags.finditer(b):
    h=m.group(); x=m.group('lit').decode('utf-8',errors='strict').strip()
    if not surf.search(h):continue
    a={k.decode(): (v1 or v2).decode() for k,v1,v2 in attr.findall(m.group('attrs'))}
    k=a.get('hw','').casefold()
    if k not in T and not surf.fullmatch(x.encode()):continue
    o.append((path,hashlib.sha256(b).hexdigest(),m.start(),x,a))
 return o
def main():
 a=argparse.ArgumentParser();a.add_argument('sources',type=Path);a.add_argument('out',type=Path); d=a.parse_args()
 for k,h in PINS.items():
  with (d.sources/k).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
 lookup=json.load(gzip.open(d.sources/'en_lookup.gz'));lemma=collections.defaultdict(list);variants=collections.defaultdict(list)
 with (d.sources/'bnc-clean2.num').open() as f:
  for i,s in enumerate(f,1):
   w,count,*_=s.rstrip().split('\t');k=lookup.get(w,w)
   if k in T:lemma[k].append(dict(line=i,spelling=w,count=int(count)))
   elif surf.fullmatch(w.encode()):variants[k].append(dict(line=i,spelling=w,count=int(count)))
 assert i==109083
 e=d.sources/'edition.zip'
 with zipfile.ZipFile(e)as z:
  n=[p for p in z.namelist() if files.fullmatch(p)]
 assert len(n) in (4049,4054), len(n)
 with concurrent.futures.ProcessPoolExecutor(max_workers=6)as x:
  loci=sorted(v for result in x.map(run,[e]*12,[n[i::12]for i in range(12)])for v in result)
 d.out.write_text(json.dumps(dict(pins=PINS,documents_scanned=len(n),raw_source_loci=loci,sharoff_scan_rows=i,source_lookup_rows=lemma,possible_spelling_variants=variants,not_IPM=True,note='Absence in this raw edition or projected extraction does not establish a sense-level zero in all approved lists, nor a global frequency bound.'),ensure_ascii=False,indent=2,sort_keys=True)+'\n')
 print(json.dumps(dict(raw_hits=len(loci),lemmatizer_hits=lemma,variants=variants,documents=len(n))))
if __name__=='__main__':main()
