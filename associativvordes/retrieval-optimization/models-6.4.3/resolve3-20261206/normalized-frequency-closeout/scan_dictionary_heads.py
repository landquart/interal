#!/usr/bin/env python3
"""Scan full editions for exact normalized competing heads and reverse forms.
Preserve raw source and line hashes. A changed dictionary edition is supplemental,
never a replacement for a prior pinned record. No model or membership assignment.
"""
import argparse,base64,collections,gzip,hashlib,json,os,unicodedata,urllib.request
from pathlib import Path
PINS={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'}
def key(s):return unicodedata.normalize('NFC',s.strip().lower())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(ed,targets,out,source=None):
 out.mkdir(parents=True,exist_ok=False);td=gzip.decompress(base64.b64decode(targets.read_text().strip(),validate=True));wanted={l:set(ws) for l,ws in json.loads(td).items()};url='https://kaikki.org/'+('dictionary' if ed=='en' else ed+'wiktionary')+'/raw-wiktextract-data.jsonl.gz';p=source or out/'source.jsonl.gz';headers={}
 if source is None:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Interal-lexical-head-audit/1'}),timeout=120) as a,p.open('wb') as b:
   headers={k:a.headers.get(k) for k in ('Last-Modified','ETag','Content-Length')};
   while chunk:=a.read(1024*1024):b.write(chunk)
 pin=sha(p);cnt=collections.Counter();h=hashlib.sha256();raw_hash=hashlib.sha256();rec=out/'records.jsonl.gz';langs=set(wanted)
 with gzip.open(p,'rb') as f,rec.open('wb') as rf,gzip.GzipFile(fileobj=rf,mode='wb',mtime=0,filename='') as g:
  for n,b in enumerate(f,1):
   raw_hash.update(b);cnt['lines']+=1;x=json.loads(b);l=x.get('lang_code');w=x.get('word');
   if l not in langs or not isinstance(w,str):continue
   # English edition covers all six languages; native editions add independent
   # native-language inventory coverage. Other language entries remain out of scope.
   if ed!='en' and l!=ed:continue
   ws=wanted[l];k=key(w);direct=k in ws;hits=sorted({key(z['form']) for z in x.get('forms',[]) if isinstance(z.get('form'),str) and key(z['form'])!=k and key(z['form']) in ws and not set(z.get('tags',[]))&{'romanization','table-tags','class','canonical'}})
   if not direct and not hits:continue
   r={'edition':ed,'language':l,'word':w,'line':n,'normalized_direct':direct,'reverse_form_hits':hits,'raw_sha256':hashlib.sha256(b).hexdigest(),'raw_base64':base64.b64encode(b).decode()};v=(canon(r)+'\n').encode();h.update(v);g.write(v);cnt['records']+=1;cnt['direct']+=direct;cnt['reverse']+=bool(hits)
   if n%1000000==0:print(ed,n,dict(cnt),flush=True)
 receipt={'schema':'stage643-complete-normalized-head-target-scan/1','edition':ed,'source_url':url,'source_sha256':pin,'original_pinned_sha256':PINS[ed],'prior_pin_match':pin==PINS[ed],'source_bytes':p.stat().st_size,'source_headers':headers,'uncompressed_source_sha256':raw_hash.hexdigest(),'target_sha256':hashlib.sha256(td).hexdigest(),'target_counts':{k:len(v) for k,v in wanted.items()},'counts':dict(cnt),'record_output_sha256':h.hexdigest(),'records_gzip_sha256':sha(rec),'license':'Wiktionary CC BY-SA / GFDL; Wiktextract extraction','source_role':'prior_pinned' if pin==PINS[ed] else 'new_supplemental_version_not_replacement','membership_changes':0,'status':'complete_edition_scan'};(out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt),flush=True)
 if source is None:p.unlink()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--edition',choices=PINS,required=True);p.add_argument('--targets',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path);a=p.parse_args();run(a.edition,a.targets,a.out,a.source)
