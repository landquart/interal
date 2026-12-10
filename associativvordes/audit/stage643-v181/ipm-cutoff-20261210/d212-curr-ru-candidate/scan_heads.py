"""Read and compare both full checksum-locked frozen Russian dictionary editions."""
import gzip,json,concurrent.futures,hashlib,sys
LOCKS=('86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e','98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da')
HEADS={'конкурс','конкуренция'}
def process(z):
 path,lock=z
 with open(path,'rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
 assert sha==lock
 found=[]; n=0
 with gzip.open(path,'rb') as f:
  for n,line in enumerate(f,1):
   if 'конкур'.encode() not in line and b'\\u' not in line: continue
   x=json.loads(line)
   if x.get('lang_code')=='ru' and x.get('word','').casefold() in HEADS:
    found.append({'line':n,'sha256':hashlib.sha256(line).hexdigest(),
     **{k:x[k] for k in ('word','pos','etymology_text','etymology_texts','etymology_templates','etymology_number') if k in x},
     'senses':[{'i':i,**{k:s[k] for k in ('glosses','alt_of','form_of','tags') if k in s}} for i,s in enumerate(x['senses'])]})
 return {'archive_sha256':sha,'lines':n,'exact_heads':found}
with concurrent.futures.ThreadPoolExecutor() as ex:
 a=list(ex.map(process,zip(sys.argv[1:3],LOCKS)))
assert [x['lines'] for x in a]==[443260,2737018]
print(json.dumps(a,ensure_ascii=False,sort_keys=True,indent=2))
