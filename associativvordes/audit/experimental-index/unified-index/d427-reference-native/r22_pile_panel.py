"""One fixed reproducible Stage1 frequency frame, not silently equated to Stage2. Private contexts never written to public receipts."""
import zstandard,io,json,re,hashlib,heapq,collections,sys,pathlib
from r18_public_native_screen import sha
H=pathlib.Path(__file__).parent
KEYS={'pile':r'piles?','autumn':r'autumns?','eagle':r'eagles?','urine':r'urines?','pore':r'pores?','atom':r'atoms?','pilus':r'pilus|pili','pelage':r'pelages?'}
PAT=re.compile(r'(?<![A-Za-z])(?:'+'|'.join(f'(?P<{k}>{v})' for k,v in KEYS.items())+r')(?![A-Za-z])',re.I)
N=64;SEED='D427_ENGLISH_PILOT_R22_V1_FIXED_64_27DEC'
def main():
 core=H/'Interal_EN_Mixed_1.0.jsonl.zst';assert sha(core)=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
 count=collections.Counter();samples=collections.defaultdict(list);n=total=0
 with core.open('rb') as f:
  for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f)):
   row=json.loads(line);txt=row['text'];n+=1;total+=row['words']
   for m in PAT.finditer(txt):
    w=m.lastgroup;s=m.start();addr=(row['genre'],str(row['id']),s);hv=hashlib.sha256(json.dumps([SEED,w,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest();i=int.from_bytes(hv,'big');count[w]+=1;heap=samples[w];val=(-i,addr,txt[max(s-68,0):s]+'<'+m.group()+'>'+txt[m.end():m.end()+80])
    if len(heap)<N:heapq.heappush(heap,val)
    elif -i>heap[0][0]:heapq.heapreplace(heap,val)
 assert (n,total)==(111117,50000000)
 res={w:{'M':count[w],'samples':[[i,*a,txt] for i,(_,a,txt) in enumerate(sorted(samples[w],reverse=True))]} for w in KEYS}
 (H/'r22-pile-contexts.PRIVATE.json').write_text(json.dumps(res,ensure_ascii=False))
 print(n,total,count,flush=True)
if __name__=='__main__':main()
