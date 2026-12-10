"""Find source-declared forward/reverse forms without mining spelling to invent ancestry."""
from pathlib import Path
import gzip,sys,json,hashlib,re
D=Path(sys.argv[1])
t={'ascribable','veritably','laboriousness','gratuitousness','habitability','malevolently','resembler','nonvocational','non-vocational','pseudodementia','nondemented','bronchoprovocation','pseudo-dementia','broncho-provocation','non-demented'}
B=re.compile(b'"(?:'+b'|'.join(w.encode() for w in sorted(t))+b')"',re.I)
a=[]
with gzip.open(D,'rb') as f:
 for i,line in enumerate(f,1):
  if not B.search(line):continue
  p=json.loads(line)
  if p.get('lang_code')!='en':continue
  w=p.get('word','')
  ed=[(lab,v) for s in p.get('senses',[]) for lab in ('alt_of','form_of','compound_of') for v in s.get(lab,[]) if v.get('word','').casefold() in t]
  if w.casefold() not in t and not ed:continue
  a.append({'word':w,'pos':p['pos'],'line':i,'raw_sha':hashlib.sha256(line.rstrip(b'\n')).hexdigest(),'forms':p.get('forms',[]),'incoming':ed,'senses':[{k:s.get(k) for k in ('glosses','id','alt_of','form_of')} for s in p.get('senses',[])]})
assert i==1499161
with D.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
print(json.dumps(a,ensure_ascii=False,sort_keys=True,indent=2))
