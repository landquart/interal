"""Private source-side complete stratified corpus reader for fixed national lemma/POS: never publishes the source texts. Validates all blocks against owner canonical tag manifest; reuses existing 401 verified blocks."""
import ast,zipfile,pathlib,re,hashlib,heapq,io,zstandard,json,collections,sys
H=pathlib.Path('.')
def keys():
 mod=ast.parse((H/'r47_fr_scope.py').read_text());base=ast.literal_eval(next(n.value for n in mod.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='keys'));extra=dict(martyr='NOUN',martyre='NOUN',flûte='NOUN',professeur='NOUN',histoire='NOUN',menacer='VERB');return base,extra
BASE,EXTRA=keys();K=BASE|EXTRA
def seed(w):return 'R47-fixed64-fr' if w in BASE else 'R39-fixed64-fr'
def priority(w,addr):return int.from_bytes(hashlib.sha256(json.dumps([seed(w),w,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
def ann():
 z=zipfile.ZipFile(H/'Interal_FR_Stage4_Complete_1425_Recovery_R15.zip');m={r['block']:r for r in map(json.loads,z.read('canonical/span-audit-manifest.jsonl').splitlines())};assert len(m)==1425;return m
def chunk(zip_path,dst):
 p=pathlib.Path(zip_path);m=ann();blocks={};q=collections.defaultdict(list);counts=collections.Counter();hh=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
 pats=tuple(w.encode() for w in K)
 with zipfile.ZipFile(p) as arc:
  for name in sorted(arc.namelist()):
   if not re.fullmatch(r'blk-\d{5}\.jsonl\.zst',name):continue
   ix=int(name[4:9]);b=arc.read(name);h=hashlib.sha256(b).hexdigest();assert ix not in blocks and m[ix]['block_sha256']==h;blocks[ix]=h
   for ln in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b))):
    low=ln.lower()
    if not any(w in low for w in pats):continue
    row=json.loads(ln);tokens=[(w,(parent[0],parent[1])) for sent in row[6] for parent in sent for w in parent[2]]
    for j,(tok,pos) in enumerate(tokens):
     if len(tok)<3:continue
     sw,w,upos=tok[:3]
     if K.get(w)!=upos:continue
     addr=[ix,row[0],row[1],j,pos[0],pos[1]];hs=q[w];counts[w]+=1;hv=priority(w,addr)
     if len(hs)>=64 and hs[0][0]>=-hv:continue
     txt=' '.join((str(a[0]) if a[0] else str(a[1])) if k!=j else '<'+str(sw)+'>' for k,(a,p0) in enumerate(tokens[max(0,j-12):j+14],max(0,j-12)));v=(-hv,addr,txt)
     if len(hs)<64:heapq.heappush(hs,v)
     else:heapq.heapreplace(hs,v)
 out={'source_archive_name':p.name,'source_archive_sha':hh,'blocks':blocks,'hits':{w:{'M':counts[w],'sample':[[i,*addr,t] for i,(_,addr,t) in enumerate(sorted(hs,reverse=True))]} for w,hs in q.items()}}
 assert len(blocks)==64;pathlib.Path(dst).write_text(json.dumps(out,ensure_ascii=False));print(p.name,len(blocks),'ok',flush=True)
def join(dst):
 src=[json.load(open('r47-fr.PRIVATE.json')),json.load(open('r39-fr.PRIVATE.json'))];blocks={int(k):v for k,v in src[0]['block_hashes'].items()};assert src[0]['block_hashes']==src[1]['block_hashes'] and len(blocks)==401
 tot=collections.Counter();rows=collections.defaultdict(list);archives={}
 for w in K:
  d=src[0 if w in BASE else 1]['hits'].get(w,{});tot[w]+=d.get('M',0);rows[w].extend(d.get('sample',[]))
 for p in sorted((H/'r48-fr-chunks.private').glob('*.json')):
  d=json.load(open(p));bg={int(k):v for k,v in d['blocks'].items()};assert not set(blocks)&set(bg);blocks.update(bg);archives[d['source_archive_name']]=d['source_archive_sha']
  for w,v in d['hits'].items():tot[w]+=v['M'];rows[w].extend(v['sample'])
 m=ann();assert len(blocks)==1425 and all(m[i]['block_sha256']==v for i,v in blocks.items())
 out={}
 for w,rs in rows.items():
  rs=sorted(rs,key=lambda r:priority(w,r[1:-1]))[:64];assert len({tuple(r[1:-1]) for r in rs})==len(rs);out[w]={'M':tot[w],'UPOS':K[w],'sample':[[j,*r[1:]] for j,r in enumerate(rs)]}
 pathlib.Path(dst).write_text(json.dumps(dict(N=49652906,source=src[0]['source'],block_hashes=blocks,extra_archives=archives,hits=out),ensure_ascii=False));print(tot,flush=True)
if sys.argv[1]=='chunk':chunk(*sys.argv[2:])
elif sys.argv[1]=='join':join(*sys.argv[2:])
