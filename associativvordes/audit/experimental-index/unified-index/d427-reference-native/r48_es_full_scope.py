"""Private full ES token frames for predeclared surface paradigms. Input is a hash-pinned zstd stream; no raw passages for publication. Both source parts together share the official total denominator."""
import collections,re,json,hashlib,heapq,io,pathlib,sys,zstandard
H=pathlib.Path('.')
F={'pulmón':'pulm(?:ón|ones)','caza':'cazas?','cazar':'cazar|cazando|cazad[oa]s?|cazaban?|cazaron|cazan|cazaste|cazó|cace|cacen|cacemos|cazamos|cazarán?|cazadoramente','copia':'copias?','historia':'historias?','arte':'artes?','profesor':'profesor(?:es|a|as)?','mártir':'mártir(?:es)?','sí­laba':'sílabas?','flauta':'flautas?','momia':'momias?','posta':'postas?','correo':'correos?','orquesta':'orquestas?','dialecto':'dialectos?','colonia':'colonias?','industria':'industrias?','amenaza':'amenazas?','amenazar':'amenazar|amenazando|amenazad[oa]s?|amenazaron|amenazan|amenazaba[n]?|amenazó|amenacen|amenace','pelo':'pelos?','poro':'poros?','causa':'causas?','organizar':'organizar|organizando|organizad[oa]s?|organizó|organizaron','órgano':'órganos?','uso':'usos?','útil':'útil(?:es)?','continuar':'continuar|continúan|continuó|continuaron|continuaba[n]?','presentar':'presentar|presentaron|presentó|presentaba[n]?','hígado':'hígados?','corazón':'coraz(?:ón|ones)','oreja':'orejas?','oído':'oídos?','rey':'rey(?:es)?','reina':'reinas?','dedo':'dedos?','gato':'gat[oa]s?','perro':'perr[oa]s?','boca':'bocas?','lengua':'lenguas?','leche':'leches?','piel':'piel(?:es)?','agua':'aguas?','árbol':'árbol(?:es)?','huevo':'huevos?','pájaro':'pájaros?','pez':'pez|peces','fuego':'fuegos?','estrella':'estrellas?','sed':'sed','sudor':'sudor(?:es)?','carne':'carnes?','hambre':'hambres?','bosque':'bosques?','montaña':'montañas?','noche':'noches?','día':'días?','libro':'libros?'}
F['sílaba']=F.pop('sí­laba');F['cazar']=F['cazar'].replace('|cazadoramente','')
keys=list(F);R=re.compile(r'(?<![\w-])(?:'+'|'.join(f'(?P<w{i}>{F[k]})' for i,k in enumerate(keys))+r')(?![\w-])',re.I)
# Same forms and boundaries, factored into a trie to avoid 60 alternatives at every word.
from re import _parser as rp, _constants as rc
def expand(tree):
 out=['']
 for op,val in tree:
  if op==rc.LITERAL:parts=[chr(val)]
  elif op==rc.IN:
   assert all(q==rc.LITERAL for q,v in val);parts=[chr(v) for _,v in val]
  elif op==rc.BRANCH:parts=[v for one in val[1] for v in expand(one)]
  elif op==rc.SUBPATTERN:parts=expand(val[3])
  elif op==rc.MAX_REPEAT:
   mn,mx,sub=val;assert (mn,mx) in ((0,1),(1,1));parts=([''] if mn==0 else [])+expand(sub)
  else:raise AssertionError((op,val))
  out=[a+b for a in out for b in parts]
 return out
surfaces={};trie={}
for key in keys:
 for word in expand(rp.parse(F[key],0)):
  surfaces.setdefault(word,key);t=trie
  for ch in word:t=t.setdefault(ch,{})
  t['']=None
def pattern(t):
 body='|'.join(re.escape(ch)+pattern(node) for ch,node in t.items() if ch)
 if not body:return ''
 return '(?:'+body+')'+('?' if '' in t else '')
FAST=re.compile(r'(?<![\w-])'+pattern(trie)+r'(?![\w-])',re.I)
def chosen(surface):
 return surfaces.get(surface.casefold()) or next(k for k in keys if re.fullmatch(F[k],surface,re.I))
def priority(w,addr):return int.from_bytes(hashlib.sha256(json.dumps(['R48-ES-clean-full',w,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
def scan(part,dst):
 h=hashlib.sha256();base=sys.stdin.buffer
 class Tap(io.RawIOBase):
  def readable(self):return True
  def readinto(self,b):
   v=base.read(len(b));h.update(v);b[:len(v)]=v;return len(v)
 fd=io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BufferedReader(Tap())));counts=collections.Counter();qs=collections.defaultdict(list);docs=set();salt='ES'+part
 for line in fd:
  row=json.loads(line);id=row['id'];assert id not in docs;docs.add(id);t=row['text']
  for m in FAST.finditer(t):
   k=chosen(m.group());i=m.start();addr=[salt,id,i];rank=priority(k,addr);q=qs[k];counts[k]+=1
   if len(q)>=96 and q[0][0]>=-rank:continue
   v=(-rank,addr,t[max(0,i-93):i]+'<'+m.group()+'>'+t[m.end():m.end()+94])
   if len(q)<96:heapq.heappush(q,v)
   else:heapq.heapreplace(q,v)
 pin={'1':'f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728','2':'a6fd4c3db3385b057e4998c0418b092da8eedf867a9fb3ea3cd6124bde049104'}[part];assert h.hexdigest()==pin
 a={'source':pin,'part':part,'N':265920911,'docs':len(docs),'hits':{w:{'M':counts[w],'sample':[[ix,*addr,tx] for ix,(_,addr,tx) in enumerate(sorted(q,reverse=True))]} for w,q in qs.items()}}
 pathlib.Path(dst).write_text(json.dumps(a,ensure_ascii=False));print('ES',part,len(docs),counts,flush=True)
def join(dst):
 src=[json.load(open('r48-es'+p+'.PRIVATE.json')) for p in ('1','2')];out={};assert src[0]['N']==src[1]['N']
 for w in keys:
  vals=[d['hits'].get(w,{'M':0,'sample':[]}) for d in src];rows=sorted([row for v in vals for row in v['sample']],key=lambda r:priority(w,r[1:-1]))[:96]
  assert len({tuple(r[1:-1]) for r in rows})==len(rows);out[w]={'M':sum(v['M'] for v in vals),'sample':[[i,*r[1:]] for i,r in enumerate(rows)]}
 pathlib.Path(dst).write_text(json.dumps({'N':src[0]['N'],'source_parts':[d['source'] for d in src],'hits':out},ensure_ascii=False));print('joint',len(out),flush=True)
if sys.argv[1]=='scan':scan(*sys.argv[2:])
if sys.argv[1]=='join':join(*sys.argv[2:])
