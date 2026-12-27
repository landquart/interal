"""Private contextual extraction/English. Use authenticated EMC plus r22_final_emc_floor.py; don't publish corpus snippets."""
import collections,re,json,hashlib,heapq,io,zipfile,zstandard
from r22_final_emc_floor import H,sha,clean_func,GENRES
W={'school':'schools?','art':'arts?','martyr':'martyrs?','flute':'flutes?','captain':'captains?','syllable':'syllables?','vote':'votes?','scholastic':'scholastic','voter':'voters?','artisan':'artisans?','capillary':'capillar(?:y|ies)'}
R=re.compile(r"(?<![\w’'-])(?:"+'|'.join(f'(?P<{k}>{v})' for k,v in W.items())+r")(?![\w’'-])",re.I)
def main():
 core=H/'Interal_EN_Mixed_1.0.jsonl.zst';assert sha(core)=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
 clean=clean_func();heaps=collections.defaultdict(list);counts=collections.defaultdict(collections.Counter)
 z=zipfile.ZipFile(H/'Interal_EN_Mixed_English_Frequencies.zip');bm=z.read('qa/stage2-clean-manifest.json');assert hashlib.sha256(bm).hexdigest()=='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4';losses=json.loads(bm)['primary_not_reselected_documents_by_genre']
 with core.open('rb') as fd:
  for ln in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fd)):
   row=json.loads(ln);g=row['genre'];t=row['text']
   if g not in GENRES or not R.search(t):continue
   text,patch,err=clean(row)
   if err or patch or text!=t:continue
   singles={}
   for hit in R.finditer(t):singles.setdefault(hit.lastgroup,hit)
   for w,hit in singles.items():
    i=hit.start();addr=[g,str(row['id']),i];h=int.from_bytes(hashlib.sha256(json.dumps(['R32-EN-scope-v1',w,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
    hh=heaps[w];v=(-h,addr,t[max(0,i-90):i]+'<'+hit.group()+'>'+t[hit.end():hit.end()+95]);counts[w][g]+=1
    if len(hh)<64:heapq.heappush(hh,v)
    elif hh[0][0]<-h:heapq.heapreplace(hh,v)
 out={w:{'M':sum(counts[w].values()),'max_loss':sum(min(n,losses.get(g,0)) for g,n in counts[w].items()),'sample':[[ix,*addr,txt] for ix,(_,addr,txt) in enumerate(sorted(heaps[w],reverse=True))]} for w in W}
 (H/'r32-english.PRIVATE.json').write_text(json.dumps(out,ensure_ascii=False));print([(w,v['M'],v['max_loss']) for w,v in out.items()])
if __name__=='__main__':main()
