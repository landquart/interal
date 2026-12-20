#!/usr/bin/env python3
"""Private compact fallback for the exact external lexical-screen witnesses, not a corpus dataset."""
import argparse,hashlib,io,json,os,pathlib,runpy,tempfile
import zstandard as Z

def import_code(path):return runpy.run_path(str(path))
def hashes(m):return {k:v[1] for k,v in m['PINNED'].items()}

def flat(e):
 return [(0,l,p,i) for (l,p),i in sorted(e.types.items())]+[(1,l) for l in sorted(e.proper)]+[(2,l,p) for l,p in sorted(e.ud_surface)]+[(3,l,p,n) for (l,p),n in sorted(e.ud_n.items())]+[(4,l) for l in sorted(e.known_conj)]

def consume(e,cache,expect,m):
 h=hashlib.sha256(); n=0
 with Z.open(cache,'rb') as raw,io.BufferedReader(raw) as z:
  x=next(z);h.update(x);k,q=json.loads(x)
  assert k=='header' and q['versions_exact'] and q['sha256_for_raw_lexical_inputs']==hashes(m)
  for x in z:
   h.update(x);n+=1;c,*k=json.loads(x)
   if c==0:l,p,i=k;assert (l,p) not in e.types;e.types[l,p]=i
   elif c==1:(l,)=k;assert l not in e.proper;e.proper.add(l)
   elif c==2:l,p=k;assert (l,p) not in e.ud_surface;e.ud_surface.add((l,p))
   elif c==3:l,p,i=k;assert (l,p) not in e.ud_n;e.ud_n[l,p]=i
   elif c==4:(l,)=k;assert l not in e.known_conj;e.known_conj.add(l)
   else:raise ValueError('unsupported fallback lexical record')
 assert n==q['records'] and h.hexdigest()==expect
 return n

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('classifier',type=pathlib.Path);p.add_argument('references',type=pathlib.Path);p.add_argument('morphynet',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
 m=import_code(a.classifier);e=m['prepared'](a.references,a.morphynet);rows=flat(e);sig=m['sha'](a.classifier)
 header=['header',{'kind':'exact_private_cache_of_public_lexical_evidence','classifier_SHA256':sig,'records':len(rows),'versions_exact':True,'sha256_for_raw_lexical_inputs':hashes(m)}]
 f=a.out;h=hashlib.sha256()
 with tempfile.NamedTemporaryFile(dir=f.parent,delete=False) as t:
  x=pathlib.Path(t.name)
  try:
   with Z.ZstdCompressor(level=7,write_checksum=True,threads=0).stream_writer(t,closefd=False) as z:
    for r in (header,*rows):
     q=m['jc'](r); h.update(q);z.write(q)
   t.flush();os.fsync(t.fileno())
   e2=m['Evidence']();n=consume(e2,x,h.hexdigest(),m);assert flat(e2)==rows
   try:os.link(x,f)
   except FileExistsError:assert m['sha'](x)==m['sha'](f)
  finally:x.unlink(missing_ok=True)
 print(m['jc']({'verified_cached_record_count':n,'public_attestation_lemma_UPOS_pairs':len(e.types),'canonical_sha256':h.hexdigest(),
    'cache_sha256':m['sha'](f),'cache_bytes':f.stat().st_size,'base_classifier_sha256':sig,'prepared_only_as_resumption_fallback':True,'not_redistributed':True}).decode(),end='')
if __name__=='__main__':main()
