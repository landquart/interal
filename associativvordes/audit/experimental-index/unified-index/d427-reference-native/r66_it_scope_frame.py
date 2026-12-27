"""One original Italian Mixed stream; exclude every document touched by the signed final foreign-language mask. No corpus passages are exported."""
import sqlite3,pathlib,io,zstandard,sys,re,hashlib,json,heapq,collections
masks,output=sys.argv[1:];idmask=set()
for b in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(open(masks,'rb'))):idmask.add(json.loads(b)['id'])
forms={'sillaba':'sillaba sillabe','martire':'martire martiri','mummia':'mummia mummie','flauto':'flauto flauti','aquila':'aquila aquile','colonia':'colonia colonie','copia':'copia copie','causa':'causa cause','capitano':'capitano capitani','poesia':'poesia poesie','codice':'codice codici','spazio':'spazio spazi','anatomia':'anatomia anatomie','pelo':'pelo peli','presentare':'presentare presento presenti presenta presentiamo presentate presentano presentava presentavano presentò presentarono presentato presentata presentati presentate','polmone':'polmone polmoni','fegato':'fegato fegati','pelle':'pelle pelli','flora':'flora flore','naso':'naso nasi','rene':'rene reni','dente':'dente denti','orecchio':'orecchio orecchie orecchi','minaccia':'minaccia minacce','caccia':'caccia cacce','vendita':'vendita vendite','miseria':'miseria miserie'}
lookup={w:k for k,ws in forms.items() for w in ws.split()};reg=re.compile(r'(?<![\w-])(?:'+'|'.join(sorted(lookup,key=lambda w:(w[0],-len(w),w)))+r')(?![\w-])',re.I)
count=collections.Counter();samples=collections.defaultdict(list);hh=hashlib.sha256()
class Tap(io.RawIOBase):
 def readable(self):return True
 def readinto(self,b):
  x=sys.stdin.buffer.read(len(b));hh.update(x);b[:len(x)]=x;return len(x)
f=io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BufferedReader(Tap())));ids=set()
for line in f:
 d=json.loads(line);i=d['id'];assert i not in ids;ids.add(i)
 if i in idmask:continue
 t=d['text']
 for m in reg.finditer(t):
  k=lookup[m.group().lower()];a=[i,m.start()];rank=int.from_bytes(hashlib.sha256(json.dumps(['R66:IT',k,i,m.start()],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
  count[k]+=1;q=samples[k]
  if len(q)>=96 and q[0][0]>=-rank:continue
  v=(-rank,a,t[max(0,m.start()-70):m.start()]+'<'+m.group()+'>'+t[m.end():m.end()+71])
  if len(q)<96:heapq.heappush(q,v)
  else:heapq.heapreplace(q,v)
assert len(ids)==62329 and hh.hexdigest()=='4ee838638df19e079a9cf1b86510f93ae1feb2d61375ef69c0aa121a6a18968e' and idmask<=ids
out=dict(source=hh.hexdigest(),N=54150616,official_final_N=54019224,docs=len(ids),excluded_all_docs_with_any_foreign_mask=len(idmask),mask_sha=hashlib.file_digest(open(masks,'rb'),'sha256').hexdigest(),hits={k:{'M':count[k],'sample':[[i,*a,s] for i,(_,a,s) in enumerate(sorted(q,reverse=True))]} for k,q in samples.items()});pathlib.Path(output).write_text(json.dumps(out,ensure_ascii=False));print(len(ids),len(idmask),sorted(count.items()))
