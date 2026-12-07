from pathlib import Path
import gzip,json,hashlib,zipfile,unicodedata,re
h=lambda b:hashlib.sha256(b).hexdigest()
fs=[Path('/workspace/scratch/61b362d85208/interal641/kaikki/ru.gz'),Path('/workspace/scratch/61b362d85208/review-inputs/raw-wiktextract-data.jsonl(1)(3).gz')]
terms=['фондю','конфуз','фундирование','фундировать']; needles=[w.encode() for w in terms]
a={}
for f in fs:
 rows=[]
 for i,b in enumerate(gzip.open(f,'rb'),1):
  if not any(w in b for w in needles):continue
  try:t=json.loads(b)
  except json.JSONDecodeError:continue
  word=t.get('word') or t.get('title') or ''
  if unicodedata.normalize('NFC',word).lower() not in terms:continue
  rows.append(dict(line=i,raw_sha256=h(b),head=t))
 a[f.name]={'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest(),'rows':rows}
z=zipfile.ZipFile(Path(__file__).parent.parent.parent/'inputs'/'et11.zip')
a['archive']={}
for n in z.namelist():
 if n.startswith('database/') and n.endswith('.jsonl'):
  rows=[]
  for i,b in enumerate(z.open(n),1):
   if any(w in b for w in needles):rows.append({'line':i,'raw_sha256':h(b),'body':json.loads(b)})
  a['archive'][n]=rows
Path('scan.json').write_text(json.dumps(a,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
