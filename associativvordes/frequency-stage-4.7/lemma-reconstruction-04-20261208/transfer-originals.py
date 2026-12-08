#!/usr/bin/env python3
"""Transfer only verified public originals or source tables, without rewriting originals."""
import argparse,concurrent.futures,hashlib,json,sys,urllib.request,os
from pathlib import Path
import importlib.util
p=Path(__file__).with_name('mass-source-audit.py')
spec=importlib.util.spec_from_file_location('audit',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
PIN='525f9b560de45753a5ea01069454e72e9aa541c6'
EXTRA={
 'fr/lexik.wikipedia.lemma.cleaned_ipm6.json':('https://lexique.lectura.world/telechargements/lexik/lexik_lemmes.tsv.gz','a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23'),
}
def run(lang,out):
 out.mkdir(parents=True,exist_ok=True)
 sources=[s for s in json.loads(m.LOCK.read_text())['sources'] if s['language']==lang]
 receipt=[]
 for s in sources:
  sid=s['id'];p=out/(hashlib.sha256(sid.encode()).hexdigest()+'.raw')
  if sid in EXTRA:
   u,h=EXTRA[sid]
   try:
    r=m.download(u,p)
    assert r['sha256']==h,'wrong edition';r.update(sourceId=sid,language=lang,original_status='verified_original_table',file=p.name)
   except Exception as e:
    if p.exists():p.unlink()
    r={'sourceId':sid,'language':lang,'original_status':'unavailable','error':repr(e),'url':u}
  else:
   # Do not retry failed WaC/RNC transport URLs from the audited first pass.
   if not any(k in sid for k in ('hermit_','bnc-','corpes_','lexique383','es_wordlist','lifcach')):
    continue
   r=m.original(s,out)
   if r['original_status']!='unavailable':r['file']=p.name
   elif p.exists():p.unlink()
  receipt.append(r)
 m.dump(out/'receipt.json',receipt)
 print('RAW_TRANSFER',json.dumps(receipt,ensure_ascii=False),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--lang',required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();run(x.lang,x.out)
