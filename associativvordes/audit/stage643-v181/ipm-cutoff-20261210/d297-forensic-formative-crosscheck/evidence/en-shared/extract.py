"""One EN archive scan for exact targets and unassigned donor article paths."""
import argparse,gzip,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);a=p.parse_args()
pin='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
with a.source.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pin
wanted={'involve', 'measurably', 'motivate', 'unmotivated', 'involver', 'promotingly', 'motivation', 'incommensurability', 'incommensurable', 'incommensurate', 'promoting', 'immeasurably', 'unmeasurable', 'commensurable', 'promote', 'immeasurable', 'measure', 'involved', 'commensurate', 'evolve', 'motivated', 'evolvability', 'involvement', 'measurable', 'motivational', 'motive'}
pattern=re.compile(rb'"word":\s*"(?:'+b'|'.join(re.escape(w.encode()) for w in sorted(wanted))+rb')"')
out={}
with gzip.open(a.source,'rb') as f:
 for n,line in enumerate(f,1):
  if b'"lang_code": "en"' not in line or pattern.search(line) is None: continue
  v=json.loads(line)
  if v.get('lang_code')!='en' or v.get('word') not in wanted:continue
  rr=line.rstrip(b'\r\n')
  out[n]=dict(word=v['word'],source_line=n,source_sha256=hashlib.sha256(rr).hexdigest(),pos=v.get('pos'),etymology=v.get('etymology_text'),senses=[
   {k:s[k] for k in ('id','glosses','raw_glosses','tags','topics','alt_of','form_of') if k in s} for s in v['senses']])
print(json.dumps(dict(source_sha256=pin,articles=out),sort_keys=True,ensure_ascii=False,indent=2))
