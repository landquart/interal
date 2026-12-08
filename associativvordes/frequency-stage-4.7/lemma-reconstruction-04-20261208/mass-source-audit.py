#!/usr/bin/env python3
"""Read immutable adapted lists and original public downloads; never treat aggregate as lexical IPM."""
import argparse, concurrent.futures, csv, gzip, hashlib, json, os, re, subprocess, sys, tempfile, unicodedata, urllib.request, zipfile, tarfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'associativvordes'
LOCK=BASE/'frequency-stage-4.7/source-lock.json'
PIN='0d13a6af51105f1b5680a71ea3a3b16db4415bcf'
SOURCE_PIN='525f9b560de45753a5ea01069454e72e9aa541c6'
SHA=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def dump(p,x):
 p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def download(url,p):
 req=urllib.request.Request(url,headers={'User-Agent':'Interal-source-audit/1'})
 with urllib.request.urlopen(req,timeout=35) as r,p.open('wb') as f:
  while b:=r.read(1024*1024): f.write(b)
 return {'url':url,'bytes':p.stat().st_size,'sha256':SHA(p)}
def adapted(s):
 p=BASE/'frequency lists'/s['id']
 rec={'sourceId':s['id'],'language':s['language'],'category':s['category'],'locked_sha256':s['sha256'],'locked_records':s['records']}
 try:
  h=SHA(p); assert h==s['sha256'],('hash mismatch',h)
  d=json.loads(p.read_bytes(),object_pairs_hook=lambda pairs: dict(pairs) if len({k for k,v in pairs})==len(pairs) else (_ for _ in ()).throw(ValueError('duplicate JSON key')))
  n=0; invalid=0; exact=set(); duplicates=0; total=0.; cases=[]
  for rank,row in d.items():
   assert rank.isdecimal() and len(row)==1
   w,ipm=next(iter(row.items()))
   assert isinstance(w,str) and w and isinstance(ipm,(int,float)) and ipm>=0 and ipm<=1e6
   norm=unicodedata.normalize('NFC',w);duplicates+=norm in exact;exact.add(norm);n+=1;total+=ipm
   if w in {'signar','pugna','pugnar','sale'}:cases.append({'rank':rank,'word':w,'adapted_ipm':ipm})
  assert n==s['records']
  rec.update(adapted_verified=True,adapted_records=n,adapted_nfc_duplicates=duplicates,adapted_list_ipm_sum=total,adapted_sum_not_denominator=True,cases=cases)
 except Exception as e:rec.update(adapted_verified=False,error=repr(e))
 return rec
def original(s,work):
 sid=s['id']; lang=s['language']; rec={'sourceId':sid,'language':lang,'original_status':'unavailable','original_rows':None,'original_count_mass':None,'denominator':None,'certified':False}
 m=re.search(r'hermit_(2016|2018)_',sid); urls=[]
 if m:urls=[f'https://raw.githubusercontent.com/hermitdave/FrequencyWords/{SOURCE_PIN}/content/{m[1]}/{lang}/{lang}_full.txt']
 elif 'bnc-' in sid:urls=['https://raw.githubusercontent.com/ssharoff/robust/0c167487798b804c9128f4bf35558ea8fc1772df/bnc-clean2.num']
 elif 'corpes_' in sid:urls=['https://www.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv','https://temporalraeweb.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv']
 elif 'lexique383' in sid:urls=['https://www.lexique.org/databases/Lexique383/Lexique383.tsv']
 elif 'es_wordlist' in sid:urls=['https://openslr.trmal.net/resources/21/es_wordlist.json.tgz','https://openslr.elda.org/resources/21/es_wordlist.json.tgz']
 elif 'sorted.' in sid:
  code={'en':'uk','de':'de','fr':'fr','it':'it'}[lang];urls=[f'https://wacky.sslmit.unibo.it/lib/exe/fetch.php?media=frequency_lists:sorted.{code}.lemma.unigrams.7z']
 elif 'lifcach' in sid:urls=['https://www.mediafire.com/file/kjwcjqd0xbpq4bx/Sadowsky_%26_Martinez_-_LIFCACH-1.1_ALL.csv.zip/file']
 elif 'rnc-orig' in sid:urls=['https://corpus.leeds.ac.uk/frqc/rnc-orig.out.lpos-clean2-biwt']
 elif 'ruwac.' in sid:urls=['https://corpus.leeds.ac.uk/frqc/ruwac.out.gz.lpos-clean2-biwt']
 rec['attempts']=[]
 for i,url in enumerate(urls):
  p=work/(hashlib.sha256(sid.encode()).hexdigest()+'.raw')
  try:
   meta=download(url,p)
   if 'lifcach' in sid:
    import html
    body=p.read_text(errors='replace'); a=re.search(r'<a[^>]*id="downloadButton"[^>]*href="([^"]+)"',body) or re.search(r'href="([^"]+)"[^>]*id="downloadButton"',body)
    if not a:raise ValueError('no public download button')
    u=html.unescape(a[1]);assert u.startswith('https://download') and '.mediafire.com/' in u
    meta=download(u,p);assert zipfile.is_zipfile(p)
   if 'corpes_' in sid: assert meta['sha256']=='16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb','edition differs from previously recorded original'
   if 'es_wordlist' in sid: assert meta['sha256']=='505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d','SLR21 hash mismatch'
   if m:
    counts=0; rows=0; seen=set(); dup=0; matches={}
    with p.open(encoding='utf-8') as f:
     for line in f:
      w,c=line.rstrip('\r\n').rsplit(' ',1);assert c.isdecimal() and w
      n=int(c);counts+=n;rows+=1;dup+=w in seen;seen.add(w)
      if w in {'signar','pugna','pugnar','sale'}:matches[w]=n
    rec.update(original_status='full_surface_list_read',original_rows=rows,original_count_mass=counts,duplicate_surface_rows=dup,case_surface_counts=matches,denominator=None,reason='complete list mass observed; original corpus denominator and same-source context/lexeme allocation not established')
   elif 'lexique383' in sid:
    with p.open(encoding='utf-8-sig',newline='') as f:
     r=csv.DictReader(f,delimiter='\t');fields=r.fieldnames; assert fields and {'lemme','cgram','freqlemlivres'}<=set(fields)
     n=0;keys=set();conflicts=set();groups={}
     for row in r:
      n+=1;k=(row['lemme'],row['cgram']);v=row['freqlemlivres'];keys.add(k)
      if k in groups and groups[k]!=v:conflicts.add(k)
      groups[k]=v
    rec.update(original_status='full_native_table_read',original_rows=n,distinct_lemma_pos=len(keys),conflicting_repeated_lemma_pos=len(conflicts),fields=fields,reason='source lemma+POS count/normalized fields recovered; separate lexical homonyms and exact adaptation lineage unverified')
   elif 'sorted.' in sid:
    assert p.open('rb').read(6)==b'7z\xbc\xaf\x27\x1c','not 7z archive'
    proc=subprocess.run(['7z','l','-slt',str(p)],capture_output=True,text=True,timeout=30,check=True)
    rec.update(original_status='original_archive_recovered',archive_listing=proc.stdout[-2500:],reason='original archive retrieved; format and denominator not yet verified')
   elif 'lifcach' in sid or 'es_wordlist' in sid:
    if 'lifcach' in sid:
     with zipfile.ZipFile(p) as z: names=z.namelist()
    else:
     with tarfile.open(p) as z:names=z.getnames()
    rec.update(original_status='original_archive_recovered',archive_members=names,reason='original archive recovered; full lexical allocation and denominator not verified')
   else:
    with p.open('rb') as f: first=f.read(4096)
    assert not first.lstrip().lower().startswith((b'<!doctype',b'<html'))
    rec.update(original_status='original_table_recovered',first_lines=first.decode('utf-8',errors='replace').splitlines()[:4],reason='original table retrieved; exact columns, denominator and lexical identities require proof')
   rec.update(meta);break
  except Exception as e:rec['attempts'].append({'url':url,'error':repr(e)})
 if not urls:rec['reason']='no proven downloadable exact edition in prior registry; licensed/large or version unresolved'
 if rec['original_status']=='unavailable' and 'reason' not in rec:rec['reason']='download/format/version check failed; see attempts'
 return rec
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 lock=json.loads(LOCK.read_text());sources=lock['sources'];assert len(sources)==23 and len({s['id'] for s in sources})==23
 tree=subprocess.check_output(['git','ls-tree','-r','--name-only',PIN],cwd=ROOT,text=True).splitlines()
 matches=[p for p in tree if p.startswith('associativvordes/') and re.search(r'(stage-4\.7|stage-4\.6|stage-4\.2|models-6\.4\.3|associativ.*(?:index|registry)|membership)',p,re.I)]
 candidates=[p for p in matches if re.search(r'(?:queries|scopes|canonical|memberships|lexemes|manifest|receipt|index|handoff|registry)',Path(p).name,re.I) and not re.search(r'(review|documentary|v\d+-proof|receipt|audit|queue)',p,re.I)]
 dump(a.out/'tree-candidates.json',{'all_count':len(tree),'matched_count':len(matches),'candidates':candidates})
 print('TREE_CANDIDATES',json.dumps(candidates[:180],ensure_ascii=False),flush=True)
 with tempfile.TemporaryDirectory() as t,concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
  w=Path(t); futures={ex.submit(original,s,w):s['id'] for s in sources}
  adapted_rows=[adapted(s) for s in sources]
  orig=[f.result() for f in concurrent.futures.as_completed(futures)]
 result={'revision':PIN,'source_lock_sha256':SHA(LOCK),'sources':sorted(adapted_rows,key=lambda x:x['sourceId']),'originals':sorted(orig,key=lambda x:x['sourceId']),'source_count':23,'production_certified':0}
 dump(a.out/'04-source-recovery.json',result)
 print('SOURCE_RECOVERY',json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
