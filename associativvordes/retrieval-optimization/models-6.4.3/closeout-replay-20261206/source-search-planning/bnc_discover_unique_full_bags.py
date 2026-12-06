"""Find new original BNC document identities; not a frequency allocation."""
import gzip, json, lzma, re, collections as C, sys
from pathlib import Path
from hashlib import sha256,file_digest
from zipfile import ZipFile
from concurrent.futures import ProcessPoolExecutor
D,B=map(Path,sys.argv[1:]);sys.path.insert(0,str(D.resolve()))
from replay_bnc_identical_document_bags import tokens
from replay_bnc_document_control_links import CONTROL_1,CONTROL_2
from read_public_bnc_xml_tagged_profiles import DOC,PIN,ATTR
from replay_bnc_original_document_distributions import DOC_PIN
E=B/'edition.zip'; L=B/'bnc-doc.num.xz'; O=(b'amp',b'apos',b'doc',b'quot')
C1=tuple(x.encode() for x in CONTROL_1);C2=tuple(x.encode() for x in CONTROL_2); ALL=set(C1+C2)
MASK=(1<<256)-1
def digest(p):
    with p.open('rb') as f:return file_digest(f,'sha256').hexdigest()
assert digest(E)==PIN and digest(L)==DOC_PIN
known=gzip.decompress((D/'bnc-all-lexical-word-identical-document-controls.jsonl.gz').read_bytes())
assert sha256(known).hexdigest()=='b462b93d597c59081ded60dd8a7c7e19b683b2234fd23acaa795b2b7a6d19c39'
K={q['document'] for q in map(json.loads,known.splitlines()) if q['fully_matching_word_multiset']}
assert len(K)==42
# Order-independent candidate hash, followed by literal exact full comparison.
def ident(w,c):
 return int.from_bytes(sha256(w+b'\t'+str(c).encode()).digest(),'big')
def bagid(b):
 return len(b),sum(b.values()),sum(ident(w,c) for w,c in b.items()) & MASK
PAT=re.compile(rb'<w\b[^>]*>\s*('+b'|'.join(sorted(ALL))+rb')\s*</w>',re.I)
def chunk(paths):
 result=[]
 with ZipFile(E) as z:
  for path in paths:
   x=z.read(path); b=tokens(x)
   for w in O:b.pop(w,None)
   a=C.Counter(m[1].lower() for m in PAT.finditer(x))
   result.append((path,bagid(b),a,sha256(x).hexdigest()))
 return result
def main():
 with ZipFile(E) as z:
  paths=sorted(x for x in z.namelist() if DOC.fullmatch(x))
 assert len(paths)==4049 and len(set(paths))==len(paths)
 xml=C.defaultdict(list); agg={}; dup=set(); controls=C.defaultdict(dict)
 with ProcessPoolExecutor(max_workers=4) as ex:
  scans=ex.map(chunk,[paths[j:j+100] for j in range(0,len(paths),100)])
  prev=b''; prevds=set(); sorted_global=True
  with lzma.open(L,'rb') as f:
   for j,l in enumerate(f,1):
    w,n,d=l.rstrip().split(); d=int(d); n=int(n)
    if w!=prev: 
     if w<prev:sorted_global=False
     prev=w;prevds=set()
    if d in prevds:dup.add(d)
    prevds.add(d)
    if w in O:continue
    u=agg.get(d,(0,0,0));agg[d]=(u[0]+1,u[1]+n,u[2]+ident(w,n))
    if w in ALL:controls[d][w]=n
  assert sorted_global and j==13183627
  print(f'ledger scan: {len(agg)} groups {len(dup)} duplicate word groups',file=sys.stderr,flush=True)
  for batch in scans:
   for p,k,a,sha in batch:xml[k].append((p,a,sha))
 rev=C.defaultdict(list); potential={}; rejects=C.Counter()
 for d,(n,c,h) in agg.items():rev[n,c,h&MASK].append(d)
 for k, docs in xml.items():
  g=rev.get(k)
  if not g:continue
  if len(g)!=1 or len(docs)!=1:rejects['not_unique_on_both_sides']+=len(docs);continue
  d=g[0]; p,a,sha=docs[0]
  if d in dup:rejects['repeated_word_in_legacy_group']+=1;continue
  z=controls[d]
  groups=[[w.decode() for w in group if a[w] and a[w]==z.get(w)] for group in (C1,C2)]
  if min(map(len,groups))<10 or sum(map(len,groups))<22:rejects['too_few_disjoint_exact_control_values']+=1;continue
  if any(a[w]!=z.get(w,0) for w in ALL):rejects['fails_independent_literal_control_agreement']+=1;continue
  potential[d]=(p,sha,groups,k)
 bags=C.defaultdict(dict); merged=set()
 with lzma.open(L,'rb') as f:
  for l in f:
   w,n,d=l.rstrip().split();d=int(d)
   if d not in potential or w in O:continue
   if w in bags[d]:merged.add(d)
   bags[d][w]=int(n)
 matches=[]
 with ZipFile(E) as z:
  for d,(p,sha,groups,k) in sorted(potential.items()):
   x=z.read(p); b=tokens(x)
   for w in O:b.pop(w,None)
   if d in merged or b!=bags[d]:rejects['second_phase_exact_bag_failed']+=1;continue
   assert sha==sha256(x).hexdigest()
   fullhash=sha256(b''.join(w+b'\t'+str(n).encode()+b'\n' for w,n in sorted(b.items()))).hexdigest()
   matches.append(dict(document=p,legacy_proxy=d,exact_normalized_word_multiset_sha256=fullhash,official_XML_member_sha256=sha,distinct_terms=k[0],token_count=k[1],independent_controls=groups,prior=p in K))
 out=dict(schema='stage643-bnc-original-unique-whole-bags/1',archive_sha256=PIN,ledger_sha256=DOC_PIN,original_docs=len(paths),legacy_groups=len(agg),duplicate_groups_excluded=len(dup),rejects=dict(rejects),known=len(K),known_recovered=sum(m['prior'] for m in matches),new_matches=sum(not m['prior'] for m in matches),matches=matches,no_frequency_transfer=True)
 print(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
