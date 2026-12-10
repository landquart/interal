import gzip,hashlib,json,re,sys
from pathlib import Path
src=Path(sys.argv[1]); pat={'credibleness', 'dis-credible', 'indignatio', 'incredibly', 'indignifies', 'incrediblenesses', 'in-credible', 'in-credibleness', 'indignify', 'discredible', 'indign', 'incredible', 'dis credible', 'indignifyde', 'in-credibility', 'crediblenesses', 'indigne', 'indignantly', 'in-credibly', 'credible', 'indignant', 'incredibilities', 'indignifying', 'indignified', 'incredibleness', 'incredibility'}; q=re.compile(b'"word" *: *"(?:'+b'|'.join(t.encode() for t in sorted(pat))+b')"')
out=[]
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  if not q.search(b):continue
  j=json.loads(b)
  if j.get('lang_code')!='en' or j.get('word') not in pat:continue
  out.append({**{k:j.get(k) for k in ('pos','word','lang_code','etymology_templates','etymology_text','forms')},'senses':[{k:s.get(k) for k in ('glosses','id','alt_of','form_of')} for s in j['senses']],'line':i,'sha_without_newline':hashlib.sha256(b.rstrip(b'\n')).hexdigest()})
assert i==1499161
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
