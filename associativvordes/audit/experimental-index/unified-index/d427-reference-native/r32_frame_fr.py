"""Private extraction of noun strata from independently hash-verified FINAL French annotation blocks. One occurrence per address; corpus originals stay local."""
import collections,hashlib,io,json,pathlib,re,sys,zipfile,zstandard
H=pathlib.Path(__file__).parent
K={'école','art','martyr','martyre','flûte','capitaine','syllabe','vote','artiste'}
def run(tail=False):
 z=zipfile.ZipFile(H/'Interal_FR_Stage4_Complete_1425_Recovery_R15.zip');manifest={r['block']:r for r in map(json.loads,z.read('canonical/span-audit-manifest.jsonl').splitlines())};assert len(manifest)==1425
 official=json.loads(zipfile.ZipFile(H/'Interal_FR_Mixed_Frequency_R4_validated_experimental.zip').read('frequency-summary.json'));N=official['lexical_denominator'];assert N==49652906
 hits={k:[] for k in K};blocks={};archives={}
 for f in sorted(H.glob('Interal_FR_tagged_V4_*.zip')):
  lo=int(f.stem.split('_')[-1].split('-')[0]);
  if not (lo==1408 if tail else lo in (1216,1280,1344)):continue
  archives[f.name]=hashlib.sha256(f.read_bytes()).hexdigest();arc=zipfile.ZipFile(f)
  for n in arc.namelist():
   if not re.fullmatch(r'blk-\d{5}\.jsonl\.zst',n):continue
   ix=int(n[4:9]);b=arc.read(n);h=hashlib.sha256(b).hexdigest();assert ix not in blocks and manifest[ix]['block_sha256']==h;blocks[ix]=h
   for ln in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b))):
    if not any(k.encode() in ln.lower() for k in K):continue
    row=json.loads(ln);tokens=[(w,z) for sent in row[6] for parent in sent for w in parent[2] for z in [(parent[0],parent[1])]]
    for j,(tok,pos) in enumerate(tokens):
     if len(tok)<3:continue
     sw,l,p=tok[:3]
     if l not in K or p!='NOUN':continue
     # This receipt uses the target-invariant token coordinates, not only lemma totals.
     addr=[ix,row[0],row[1],j,pos[0],pos[1]];hashv=hashlib.sha256(json.dumps(['R32:FMC:fixed64',l,*addr],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
     text=' '.join((str(a[0]) if a[0] else str(a[1])) if k!=j else '<'+str(sw)+'>' for k,(a,p0) in enumerate(tokens[max(0,j-12):j+14],max(0,j-12)))
     hits[l].append([hashv,addr,text])
 for v in hits.values():v.sort()
 out={'N':N,'block_hashes':blocks,'archives':archives,'source_corpus_sha256':official['source_corpus_sha256'],'hits':hits};(H/('r32-fr-frame-extension.PRIVATE.json' if tail else 'r32-fr-frame.PRIVATE.json')).write_text(json.dumps(out,ensure_ascii=False))
 print('FR',len(blocks),N,{k:len(v) for k,v in hits.items()})
if __name__=='__main__':run('--tail' in sys.argv[1:])
