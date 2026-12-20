#!/usr/bin/env python3
"""Verify selected Gutenberg records against the official bibliographic catalog."""
import collections, hashlib, json, os, re, tarfile, sys
from pathlib import Path
from lxml import etree
import zstandard as Z
p=Path(__file__).resolve().parent
def sha(f):
 with f.open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
DC='{http://purl.org/dc/terms/}'; PG='{http://www.gutenberg.org/2009/pgterms/}'
def main():
  arc=p/'rdf-files.tar.bz2'; source=p/'fiction.jsonl.zst'
  if not source.exists():source=p/'gutenberg-progress.jsonl.zst'
  with Z.open(source,'rt') as f:
   docs={}
   for l in f:
    d=json.loads(l)
    if isinstance(d,list):d=d[1]
    if d:docs[d['id'].split(':')[-1]]=d
  reasons=collections.Counter(); good=[]
  with tarfile.open(arc,'r|bz2') as tf:
   for item in tf:
    m=re.search(r'/pg(\d+)\.rdf$',item.name)
    if not m or (ident:=m[1]) not in docs:continue
    fd=tf.extractfile(item)
    root=etree.parse(fd,etree.XMLParser(resolve_entities=False,no_network=True)); e=root.find('.//'+PG+'ebook')
    d=docs.pop(ident)
    if e is None or 'public domain in the usa' not in e.findtext(DC+'rights','').casefold():
     reasons['RDF rights other than public domain in the USA']+=1; continue
    roles={etree.QName(c).localname for c in e}
    if not roles.isdisjoint({'trl','adp','abr','edt'}):
     reasons['RDF translator/adaptor/abridger/editor role']+=1;continue
    d['rights_statement']=e.findtext(DC+'rights')
    d['rights_source']=f'https://gutenberg.pglaf.org/cache/epub/{ident}/pg{ident}.rdf'
    d['rights_author_dates']=[x.text for x in e.findall(DC+'creator/'+PG+'agent/'+PG+'deathdate')]
    good.append(d)
  if docs:reasons['RDF missing ebook record']=len(docs)
  authors=collections.Counter();identities=set();hashes=set()
  out=p/'fiction-verified.jsonl.zst'; tmp=out.with_suffix('.partial'); good.sort(key=lambda d: hashlib.sha256(('rights-filter/v1/'+d['id']).encode()).hexdigest()); n=0;ws=0
  with Z.open(tmp,'wb',cctx=Z.ZstdCompressor(level=11,write_checksum=True)) as f:
   for d in good:
    auth=d['author']; h=d['sha256']
    k=(re.sub(r'\W+',' ',d['title'].split('\n')[0].casefold()).strip(),auth)
    if (k in identities) or (h in hashes):reasons['exact duplicate or same title+author']+=1;continue
    if authors[auth]+d['words']>180000:reasons['author cap']+=1;continue
    f.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    identities.add(k);hashes.add(h);authors[auth]+=d['words'];n+=1;ws+=d['words']
  tmp.rename(out)
  r={'upstream_input':source.name,'upstream_sha256':sha(source),'rdf_sha256':sha(arc),'docs':n,'words':ws,'artifact_sha256':sha(out),'artifact_bytes':out.stat().st_size,'authors':len(authors),'max_author_words':max(authors.values(),default=0),'exclusions':reasons}
  (p/'fiction-verified.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
