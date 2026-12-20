#!/usr/bin/env python3
"""Compile only POS attestations and proper-name warnings from pinned public German Wiktionary WD; no corpus input."""
import argparse,collections,gzip,hashlib,json,os,pathlib,re,runpy,tempfile,unicodedata as U
import zstandard as Z
PIN='c539cb71172fb65e77c3ecfabbb70e70f41ba351ec3f153828ce4f053504a680'
SIZE=315780111

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('gz',type=pathlib.Path);p.add_argument('classifier',type=pathlib.Path);p.add_argument('dest',type=pathlib.Path);a=p.parse_args()
 e=runpy.run_path(str(a.classifier));n=collections.Counter();R=set();assert a.gz.stat().st_size==SIZE and e['sha'](a.gz)==PIN
 bad=e['FORM_OR_ERROR']|e['PROPER_SENSE']|{'no-gloss','empty-gloss','variant-of-misspelling'}
 with gzip.open(a.gz,'rt',encoding='utf-8') as q:
  for line in q:
   x=json.loads(line);n['lines']+=1
   if x.get('lang_code')!='de' or not isinstance(x.get('word'),str):continue
   l=U.normalize('NFC',x['word']);p=x.get('pos','');
   if e['form'](l) not in {'letters','mixed_alphanumeric_needs_ordinary_witness'}:continue
   s=x.get('senses',[]);
   if p in e['PROPER_POS'] or any(set(z.get('tags',[]))&e['PROPER_SENSE'] for z in s):R.add((l,'proper-possible'))
   if p not in e['WN'] and p!='conj':continue
   if any((z.get('glosses') or z.get('raw_glosses')) and not (set(z.get('tags',[]))&bad) and not z.get('form_of') and not z.get('proper_noun') for z in s):
    R.add((l,e['WN'][p] if p!='conj' else 'conj-by-independent-UD-only'))
 assert n['lines']==1028279 and len(R)>100000
 for l,p in R:n[p]+=1
 head=['header',{'source_gzip_sha256':PIN,'native_German_Wiktionary_dump':'2026-12-01','extract':'2026-12-18','kind':'auditable-public-lexical-POS-attestations-no-text','rows':len(R)}]
 h=hashlib.sha256();out=a.dest;a.dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=a.dest.parent,delete=False) as t:
  tmp=pathlib.Path(t.name)
  try:
   with Z.ZstdCompressor(level=7,write_checksum=True,threads=0).stream_writer(t,closefd=False) as z:
    for r in (head,*sorted(R)):
     x=e['jc'](r);h.update(x);z.write(x)
   t.flush();os.fsync(t.fileno())
   with Z.open(tmp,'rb') as z:assert hashlib.file_digest(z,'sha256').hexdigest()==h.hexdigest()
   try:os.link(tmp,out)
   except FileExistsError:assert e['sha'](out)==e['sha'](tmp)
  finally:tmp.unlink(missing_ok=True)
 print(e['jc']({'compiled_cache_bytes':out.stat().st_size,'compiled_cache_sha256':e['sha'](out),'canonical_sha256':h.hexdigest(),
               'counts':n,'no_corpus_added_or_published':True}).decode(),end='',flush=True)
if __name__=='__main__':main()
