"""One EN archive scan for exact targets and unassigned donor article paths."""
import argparse,gzip,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);a=p.parse_args()
pin='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
with a.source.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pin
wanted=set("Salat Kabelsalat Waldorfsalat Wortsalat Salatbar Buchstabensalat Überreaktion Reaktionsfähigkeit reaktionsfähig Reaktion reaktionär aktuell Aktualität Action Aktion Klirrfaktor Faktor Treibhauseffekt Effekt Präteritumperfekt perfekt Perfekt".split())
pattern=re.compile(rb'"word":\s*"(?:'+b'|'.join(re.escape(w.encode()) for w in sorted(wanted))+rb')"')
out={}
with gzip.open(a.source,'rb') as f:
 for n,line in enumerate(f,1):
  if b'"lang_code": "de"' not in line or pattern.search(line) is None: continue
  v=json.loads(line)
  if v.get('lang_code')!='de' or v.get('word') not in wanted:continue
  rr=line.rstrip(b'\r\n')
  out[n]=dict(word=v['word'],source_line=n,source_sha256=hashlib.sha256(rr).hexdigest(),pos=v.get('pos'),etymology=v.get('etymology_texts'),etymology_links=v.get('etymology_links'),senses=[
   {k:s[k] for k in ('id','glosses','raw_glosses','tags','topics','alt_of','form_of') if k in s} for s in v['senses']])
print(json.dumps(dict(source_sha256=pin,articles=out),sort_keys=True,ensure_ascii=False,indent=2))
