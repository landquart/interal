"""Private frame extraction, streaming only the two exact R13 FineWeb2 corpus archives. Do not publish contexts or source texts."""
import collections,re,json,hashlib,io,pathlib,sys,zstandard
H=pathlib.Path(__file__).parent
PINS={'Interal_ES_Clean_1.jsonl.zst':'f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728','Interal_ES_Clean_2.jsonl.zst':'a6fd4c3db3385b057e4998c0418b092da8eedf867a9fb3ea3cd6124bde049104'}
W={'otoño':'otoños?','pelo':'pelos?','orina':'orinas?','águila':'águilas?','poro':'poros?','alimento':'alimentos?','voto':'votos?','sílaba':'sílabas?'}
R=re.compile(r'(?<![\w-])(?:'+'|'.join(f'(?P<{k}>{v})' for k,v in W.items())+r')(?![\w-])',re.I)
def run(path):
 path=pathlib.Path(path);n=path.name;assert n in PINS and hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==PINS[n]
 hits=collections.defaultdict(list);ids=set()
 with path.open('rb') as f:
  for ln in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(f)):
   if not any(w.encode() in ln.lower() for w in W):continue
   row=json.loads(ln);id=row['id'];t=row['text'];seen=set()
   for g in R.finditer(t):
    k=g.lastgroup
    if k in seen:continue
    seen.add(k);pos=g.start();addr=[n,id,pos];hv=hashlib.sha256(json.dumps(['R25:ES:fixed64',k,*addr],ensure_ascii=False,separators=(',',':')).encode()).hexdigest();hits[k].append([hv,addr,re.sub(r'\s+',' ',t[max(0,pos-60):pos]+'<'+g.group()+'>'+t[g.end():g.end()+80])])
 for k,v in hits.items():v.sort()
 out={'input_hash':PINS[n],'N':265920911,'hits':hits};(H/('r25-'+n+'.PRIVATE.json')).write_text(json.dumps(out,ensure_ascii=False));print(n,{k:len(v) for k,v in hits.items()},flush=True)
if __name__=='__main__':run(sys.argv[1])
