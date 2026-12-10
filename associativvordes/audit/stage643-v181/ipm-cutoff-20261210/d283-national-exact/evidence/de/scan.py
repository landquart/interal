import gzip,hashlib,json,re,sys
from pathlib import Path
src=Path(sys.argv[1])
pats={w.casefold() for w in ('Konstruktionswerkstoff','Konstruktionswerkstoffe','Konstruktions-Werkstoff','Partizipialkonstruktion','Partizipialkonstruktionen','Partizipial-Konstruktion','metakognitiv','Koordinationsstörung','Koordinationsstörungen','Koordinationszahl','Koordinationszahlen')}
r=re.compile(r'"word" *: *"(?:'+'|'.join(t for t in sorted(pats))+')"',re.I)
out=[]
with gzip.open(src,'rb') as f:
 for n,line in enumerate(f,1):
  if not any(w in line.lower() for w in (b'konstruktionswerkstoff',b'partizipialkonstruktion',b'konstruktions-werkstoff',b'partizipial-konstruktion',b'metakognitiv',b'koordinationszahl',b'koordinationsst')):continue
  if not r.search(line.decode('utf-8')):continue
  x=json.loads(line)
  if (x.get('word') or '').casefold() not in pats or x.get('lang_code')!='de':continue
  out.append({k:x.get(k) for k in ('word','pos','etymology_text','forms','senses','etymology_templates')}|dict(line=n,sha256=hashlib.sha256(line.rstrip(b'\n')).hexdigest()))
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
