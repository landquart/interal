import gzip,hashlib,json,sys
from pathlib import Path
edition='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
p=Path(sys.argv[1])
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==edition
with gzip.open(p,'rb')as f:
 from itertools import islice
 r=next(islice(f,408158,408159)).rstrip(b'\r\n')
a=json.loads(r)
raw=hashlib.sha256(r).hexdigest()
assert raw=='83ebbeb7c58c6bf7a6ed901591b2bc5fb82252cf2c43e493f90bced259b4f46d'
print(json.dumps(dict(source_edition=edition,raw_sha256=raw,physical_line=408159,word=a['word'],pos=a['pos'],
                     etymology_texts=a['etymology_texts'],etymology_links=a['etymology_links'],
                     senses=[{k:s.get(k) for k in ('id','glosses','form_of','alt_of')} for s in a['senses']]),ensure_ascii=False,sort_keys=True,separators=(',',':')))
