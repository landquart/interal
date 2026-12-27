"""Private source-side proof. Part 1 only: the denominator is the full two-part corpus. No transport URLs or raw contexts are published."""
from pathlib import Path
import zstandard,io,json,re,hashlib,collections,heapq
H=Path(__file__).parent
P=H/'Interal_ES_Clean_1.jsonl.zst'
F={'escuela':'escuelas?','arte':'artes?','artista':'artistas?','mártir':'mártir(?:es)?','voto':'votos?','flauta':'flautas?','capitán':'capit(?:án|anes)','sílaba':'sílabas?'}
R=re.compile(r"(?<![\w-])(?:"+'|'.join(f'(?P<{k}>{v})' for k,v in F.items())+r")(?![\w-])",re.I)
def main():
 hsrc=hashlib.file_digest(P.open('rb'),'sha256').hexdigest();assert hsrc=='f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728'
 heaps=collections.defaultdict(list);counts=collections.Counter();docs=set()
 with P.open('rb') as f:
  for ln in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(f)):
   row=json.loads(ln);id=row['id'];assert id not in docs;docs.add(id)
   t=row['text'];seen=set()
   for g in R.finditer(t):
    k=g.lastgroup
    if k in seen:continue
    seen.add(k);i=g.start();addr=[P.name,id,i];h=int.from_bytes(hashlib.sha256(json.dumps(['R32-ES-scope-v1',k,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
    hh=heaps[k];v=(-h,addr,t[max(0,i-75):i]+'<'+g.group()+'>'+t[g.end():g.end()+80]);counts[k]+=1
    if len(hh)<64:heapq.heappush(hh,v)
    elif hh[0][0]<-h:heapq.heapreplace(hh,v)
 out={k:{'M':counts[k],'sample':[[ix,*addr,txt] for ix,(_,addr,txt) in enumerate(sorted(heaps[k],reverse=True))]} for k in F};(H/'r32-es-frame.PRIVATE.json').write_text(json.dumps({'N':265920911,'source':hsrc,'document_count':len(docs),'hits':out},ensure_ascii=False));print(counts)
if __name__=='__main__':main()
