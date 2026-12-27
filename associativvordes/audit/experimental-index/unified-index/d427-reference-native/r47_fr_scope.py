"""Private French confirmed final annotation: lemma/POS, count of addresses in the 401 verified blocks, fixed sample. No passages published."""
import zipfile,pathlib,re,hashlib,heapq,io,zstandard,json,collections
H=pathlib.Path('.')
keys={'poumon': 'NOUN', 'poste': 'NOUN', 'menace': 'NOUN', 'foie': 'NOUN', 'cœur': 'NOUN', 'oreille': 'NOUN', 'reine': 'NOUN', 'roi': 'NOUN', 'doigt': 'NOUN', 'chat': 'NOUN', 'chien': 'NOUN', 'bouche': 'NOUN', 'langue': 'NOUN', 'lait': 'NOUN', 'peau': 'NOUN', 'eau': 'NOUN', 'arbre': 'NOUN', 'œuf': 'NOUN', 'oiseau': 'NOUN', 'poisson': 'NOUN', 'feu': 'NOUN', 'étoile': 'NOUN', 'soif': 'NOUN', 'sueur': 'NOUN', 'chair': 'NOUN', 'faim': 'NOUN', 'forêt': 'NOUN', 'bois': 'NOUN', 'montagne': 'NOUN', 'nuit': 'NOUN', 'jour': 'NOUN', 'syllabe': 'NOUN', 'copie': 'NOUN', 'colonie': 'NOUN', 'dialecte': 'NOUN', 'momie': 'NOUN', 'orchestre': 'NOUN', 'industrie': 'NOUN', 'culte': 'NOUN', 'culture': 'NOUN', 'art': 'NOUN', 'utilité': 'NOUN', 'livre': 'NOUN', 'former': 'VERB', 'organiser': 'VERB', 'intégrer': 'VERB', 'utiliser': 'VERB', 'continuer': 'VERB', 'présenter': 'VERB'}
z=zipfile.ZipFile(H/'Interal_FR_Stage4_Complete_1425_Recovery_R15.zip');manifest={r['block']:r for r in map(json.loads,z.read('canonical/span-audit-manifest.jsonl').splitlines())};official=json.loads(zipfile.ZipFile(H/'Interal_FR_Mixed_Frequency_R4_validated_experimental.zip').read('frequency-summary.json'));N=official['lexical_denominator'];assert N==49652906
q=collections.defaultdict(list);counts=collections.Counter();blocks={}
for f in sorted(H.glob('Interal_FR_tagged_V4_*.zip')):
 lo=int(f.stem.split('_')[-1].split('-')[0])
 if lo not in (1024,1088,1152,1216,1280,1344,1408):continue
 ar=zipfile.ZipFile(f)
 for n in ar.namelist():
  if not re.fullmatch(r'blk-\d{5}\.jsonl\.zst',n):continue
  ix=int(n[4:9]);b=ar.read(n);h=hashlib.sha256(b).hexdigest();assert ix not in blocks and manifest[ix]['block_sha256']==h;blocks[ix]=h
  for ln in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b))):
   if not any(w.encode() in ln.lower() for w in keys):continue
   row=json.loads(ln);tokens=[(w,(parent[0],parent[1])) for sent in row[6] for parent in sent for w in parent[2]]
   for j,(tok,pos) in enumerate(tokens):
    if len(tok)<3:continue
    sw,l,p=tok[:3]
    if keys.get(l)!=p:continue
    addr=[ix,row[0],row[1],j,pos[0],pos[1]];hashv=int.from_bytes(hashlib.sha256(json.dumps(['R47-fixed64-fr',l,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big');hs=q[l];counts[l]+=1
    if len(hs)>=64 and hs[0][0]>=-hashv:continue
    text=' '.join((str(a[0]) if a[0] else str(a[1])) if k!=j else '<'+str(sw)+'>' for k,(a,p0) in enumerate(tokens[max(0,j-12):j+14],max(0,j-12)));v=(-hashv,addr,text)
    if len(hs)<64:heapq.heappush(hs,v)
    else:heapq.heapreplace(hs,v)
assert len(blocks)==401
out={l:{'M':counts[l],'loss':0,'sample':[[ix,*addr,txt] for ix,(_,addr,txt) in enumerate(sorted(hs,reverse=True))]} for l,hs in q.items()};(H/'r47-fr.PRIVATE.json').write_text(json.dumps({'N':N,'source':official['source_corpus_sha256'],'block_hashes':blocks,'hits':out},ensure_ascii=False));print('fr',counts,flush=True)
