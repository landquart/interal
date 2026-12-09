import gzip,hashlib,json,re,sys
from pathlib import Path
src=Path(sys.argv[1]); ids={9402983,110454}; out=Path(sys.argv[2])
with src.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
hits=[]
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  if i not in ids and not re.search(rb'"word"\s*:\s*"(?:Absolutzahlung|kontextsensitiv)"',b,re.I): continue
  rec=json.loads(b); senses=[{k:s[k] for k in ('glosses','raw_glosses','tags','examples','id','senseid','qualifier') if k in s} for s in rec.get('senses',[])]
  hits.append(dict(row=i,sha256=hashlib.sha256(b).hexdigest(),word=rec.get('word'),lang_code=rec.get('lang_code'),pos=rec.get('pos'),etymology_text=rec.get('etymology_text'),senses=senses))
out.write_text(json.dumps(hits,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(i,len(hits))
