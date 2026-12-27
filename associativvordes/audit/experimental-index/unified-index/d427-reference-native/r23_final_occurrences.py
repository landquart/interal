"""Private, reproducible occurrence enumeration for direct evidence. Output includes local context: never publish."""
import collections,re,zstandard,io,json,hashlib
from r22_final_emc_floor import H,sha,clean_func,GENRES
def go():
 C=clean_func();f=H/'Interal_EN_Mixed_1.0.jsonl.zst';assert sha(f)=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
 R=re.compile(r"(?<![\w’'-])(?P<atom>atoms?)\b|(?<![\w’'-])(?P<urine>urine)\b",re.I);choices=collections.defaultdict(list)
 with f.open('rb') as fd:
  for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fd)):
   d=json.loads(line);g=d['genre'];t=d['text']; 
   if g not in GENRES or not R.search(t):continue
   text,patch,err=C(d)
   if err or text is None:continue
   t=text
   seen=collections.Counter()
   for m in R.finditer(t):
    w=m.lastgroup;s=m.start();addr=[g,str(d['id']),s]
    seen[w]+=1
    if seen[w]>8:continue
    hv=hashlib.sha256(json.dumps(['R23:full-frame-per-doc-cap8-fixed64',w,*addr],ensure_ascii=False,separators=(',',':')).encode()).hexdigest();choices[w].append([hv,*addr,re.sub(r'\s+',' ',t[max(s-50,0):s]+'<'+m.group()+'>'+t[m.end():m.end()+43])])
 for w,vals in choices.items():
  vals.sort();print(w,len(vals),collections.Counter(x[1] for x in vals))
 (H/'r23-full-frame.PRIVATE.json').write_text(json.dumps(choices,ensure_ascii=False))
if __name__=='__main__':go()
