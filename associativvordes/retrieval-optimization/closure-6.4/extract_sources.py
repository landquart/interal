#!/usr/bin/env python3
import zipfile,gzip,hashlib,json,pathlib as P,sys
D=P.Path(sys.argv[1]);O=P.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
needed={'ru':{268734,99052,691242,73261,99081,39440,4149,418685,553706,149052,1152574},'de':{5812,153072,1062476,4524,243256,9638}}
PINS={'ru':('40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705','98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'),'de':('1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe')}
result=[]
for ed in ('ru','de'):
 p=D/f'Interal_locked_{ed}.zip'
 with p.open('rb') as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=PINS[ed][0]:raise ValueError('archive pin '+ed)
 with zipfile.ZipFile(p) as z:
  name=next(x for x in z.namelist() if x.endswith('.gz'))
  with z.open(name) as f:
   if hashlib.file_digest(f,'sha256').hexdigest()!=PINS[ed][1]:raise ValueError('snapshot pin '+ed)
  with gzip.GzipFile(fileobj=z.open(name)) as f:
   for i,raw in enumerate(f,1):
    if i in needed[ed]:
     a=json.loads(raw);result.append(dict(edition=ed,line=i,raw_sha256=hashlib.sha256(raw).hexdigest(),line_without_eol_sha256=hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest(),article=a))
    if i>=max(needed[ed]):break
 print(ed,i,len(result),flush=True)
if len(result)!=sum(map(len,needed.values())):raise ValueError('missing source locator')
(O/'source-records.jsonl').write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in result))
