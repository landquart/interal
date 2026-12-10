import gzip,hashlib,json,sys,re
words=set('Direktive Transporteur Rekonstruktion Reflex Reflektor Attraktion korrektiv Container kontinent'.split())
keys={x.casefold() for x in words}; by=[]
for edition,p in enumerate(sys.argv[1:]):
 a=[];s=hashlib.sha256()
 class Reader:
  def __init__(self,f):self.f=f
  def read(self,sn=-1):
   d=self.f.read(sn);s.update(d);return d
 pat=re.compile(rb'"word"\s*:\s*"('+b'|'.join(w.encode() for w in sorted(words|keys|{w.title() for w in words}))+rb')"',re.I)
 with open(p,'rb') as raw,gzip.GzipFile(fileobj=Reader(raw)) as z:
  for i,x in enumerate(z,1):
   match=pat.search(x)
   if not match or match[1].decode().casefold() not in keys:continue
   j=json.loads(x)
   if j.get('lang_code')=='de' and j.get('word','').casefold() in keys:
    a.append(dict(line=i,sha256=hashlib.sha256(x).hexdigest(),word=j['word'],pos=j.get('pos'), etymology_text=j.get('etymology_text'),etymology_texts=j.get('etymology_texts'), senses=[dict(glosses=a.get('glosses') or a.get('raw_glosses'),form_of=a.get('form_of'),alt_of=a.get('alt_of')) for a in j.get('senses',[])]))
 by.append(dict(sha256=s.hexdigest(),line_count=i,heads=a))
print(json.dumps(by,ensure_ascii=False,indent=2))
