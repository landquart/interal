import gzip,hashlib,json,re,sys
from pathlib import Path
src=Path(sys.argv[1])
W={x.casefold() for x in ('Sonderkurs','Interim','Effektivstand','Direktträger','Höllenspektakel')}
h=lambda b:hashlib.sha256(b).hexdigest()
with src.open('rb') as f: edition=hashlib.file_digest(f,'sha256').hexdigest()
assert edition=='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
read=[]
needles=[json.dumps(w,ensure_ascii=a).encode().lower() for w0 in W for w in (w0,w0.capitalize()) for a in (True,False)]
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  if not any(w in b.lower() for w in needles):continue
  x=json.loads(b);n=x.get('word','')
  if x.get('lang_code')!='de' or n.casefold() not in W:continue
  read.append(dict(line=i,edition=edition,raw_sha256=h(b.rstrip(b'\r\n')),word=n,raw=x))
text=''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in read)
Path(sys.argv[2]).write_text(text)
print([(a['word'],a['line'],a['raw']['pos'],len(a['raw']['senses'])) for a in read])
