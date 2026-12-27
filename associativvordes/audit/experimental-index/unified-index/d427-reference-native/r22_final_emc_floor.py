"""Conservative confidence floor for the FINAL approved EMC from a finite, predeclared one-token-per-unchanged-Stage1-document frame; never transfer a Stage1 upper bound."""
import ast,types,hashlib,html,re,io,zstandard,json,collections,heapq,math,pathlib,zipfile,sys
H=pathlib.Path(__file__).parent
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
SEED='D427_ENGLISH_FLOOR_V1_27DEC_60';N=60
FORMS={'atom':'atoms?','autumn':'autumns?','urine':'urines?','eagle':'eagles?'}
R=re.compile(r"(?<![\w’'-])(?:"+'|'.join('(?P<'+k+'>'+v+')' for k,v in FORMS.items())+r")(?![\w’'-])",re.I)
GENRES={'blog','encyclopedia','fiction','forum','journalism','speech','conversation'} # no news-loss penalty; fixed before seeing contexts
def clean_func():
 z=zipfile.ZipFile(H/'Interal_EN_Mixed_1.0_materials.zip');sfile=z.read('pipeline/build.py').decode();mod=ast.parse(sfile);sel=[]
 for v in mod.body:
  if isinstance(v,ast.Assign) and isinstance(v.targets[0],ast.Name) and v.targets[0].id in ('WORDS','TARGET') or isinstance(v,ast.FunctionDef) and v.name=='wordcount':sel.append(v)
 ns={'re':re};exec(compile(ast.Module(sel,[]),'stage1_wordcount','exec'),ns);stem=types.SimpleNamespace(**{k:ns[k] for k in ('WORDS','TARGET','wordcount')})
 c=(H/'r22-en-clean_stage2.py').read_text();gl={'s':stem,'re':re,'html':html};exec(c[c.index('URL=re.compile'):c.index('def good_original')],gl);return gl['clean']
def scan():
 core=H/'Interal_EN_Mixed_1.0.jsonl.zst';assert sha(core)=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
 clean=clean_func();heaps=collections.defaultdict(list);counts=collections.defaultdict(collections.Counter)
 z=zipfile.ZipFile(H/'Interal_EN_Mixed_English_Frequencies.zip');bm=z.read('qa/stage2-clean-manifest.json');assert hashlib.sha256(bm).hexdigest()=='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4';m=json.loads(bm);losses=m['primary_not_reselected_documents_by_genre']
 with core.open('rb') as fd:
  for ln in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fd)):
   row=json.loads(ln);g=row['genre'];t=row['text']
   if g not in GENRES or not R.search(t):continue
   text,patch,err=clean(row)
   if err or patch or text!=t:continue
   singles={}
   for hit in R.finditer(t):singles.setdefault(hit.lastgroup,hit)
   for w,hit in singles.items():
    i=hit.start();addr=[g,str(row['id']),i];h=int.from_bytes(hashlib.sha256(json.dumps([SEED,w,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big');hheap=heaps[w];v=(-h,addr,t[max(0,i-75):i]+'<'+hit.group()+'>'+t[hit.end():hit.end()+85]);counts[w][g]+=1
    if len(hheap)<N:heapq.heappush(hheap,v)
    elif hheap[0][0]<-h:heapq.heapreplace(hheap,v)
 out={w:{'M':sum(counts[w].values()),'genre_counts':counts[w],'max_loss':sum(min(n,losses.get(g,0)) for g,n in counts[w].items()),'sample':[[ix,*addr,txt] for ix,(_,addr,txt) in enumerate(sorted(heaps[w],reverse=True))]} for w in FORMS}
 (H/'r22-final-frame.PRIVATE.json').write_text(json.dumps(out,ensure_ascii=False));print([(w,v['M'],v['max_loss'],len(v['sample'])) for w,v in out.items()])
if __name__=='__main__':scan()
