from pathlib import Path
import hashlib,json,sqlite3,collections,gzip,sys,re,struct
A=Path('/workspace/library-files/primary_restore');root=Path('/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5')
sys.path.insert(0,str(A/'auxiliary'));from formal_index_r19 import member,loads
q=sqlite3.connect('file:/tmp/d424-verified-r26.sqlite?mode=ro',uri=True)
source=Path('/tmp/r27-en.tsv');assert hashlib.sha256(source.read_bytes()).hexdigest()=='6295cd9a0e72e260298d8d80dc1e512e5d37ea44617dd2df6fbeef02f50bcc3f'
D=collections.defaultdict(list);AA=collections.defaultdict(set)
for ln,b in enumerate(source.open('rb'),1):
 v=b.decode().rstrip('\r\n').split('\t')
 if len(v)!=4:continue
 base,w,tag,seg=v;AA[w].add(base)
 if not w.isascii() or not w.isalpha() or w!=w.lower() or not base.isascii() or not base.isalpha() or base!=base.lower():continue
 pieces=seg.split('|');p=tag[:1]
 if len(pieces)!=2 or base!=pieces[0] or w!=''.join(pieces) or (p,pieces[1]) not in {('N','s'),('N','es'),('V','s'),('V','es'),('V','ed'),('V','ing')}:continue
 if tag not in ('N|PL','V|PST','V|V.PTCP;PST','V|V.PTCP;PRS','V|PRS;3;SG'):continue
 D[w].append((base,pieces[1],tag,ln))
C=collections.Counter();out=[]
mode=sys.argv[1];bs=range(0,256,32) if mode=='pilot' else [i for i in range(256) if i%32]
for h in bs:
 b=f'{h:02x}.json.gz';path='members/en/'+b;g,weak,_=member(q,root,path)
 fs=loads(gzip.decompress((root/'families'/b).read_bytes()));basegit=(root/'families'/b).read_bytes()
 C['shards']+=1;off=0
 for fid,rows in g.items():
  if fs[fid].get('source')!='surface_singleton':off+=len(rows);continue
  for j,r in enumerate(rows,off):
   w=r['word'];C['surface']+=1
   if w not in D:continue
   for ci,co in enumerate(r.get('components',[])):
    surf=co.get('surface','')
    if not surf or fid!='surface:en:'+surf or co.get('canonical_candidate')!=surf:continue
    for ei,e in enumerate(co.get('evidence',[])):
     if e.get('type')!='compound_morphology' or e.get('source')!='candidate_index' or e.get('path')!=[w,surf,surf]:continue
     C['exact_path_inflected_candidate']+=1
     starts=[m.start() for m in re.finditer('(?='+re.escape(surf)+')',w)]
     if len(starts)!=1 or len(AA[w])!=1:continue
     start=starts[0];end=start+len(surf)
     rr=[v for v in D[w] if start<len(v[0])<end and surf not in v[0]]
     if not rr:continue
     p0,suf,tag,line=rr[0];out.append([path,j,fid,r['lemma_id'],ci,ei,start,end,p0,w,surf,suf,rr,j in weak]);C['straddles']+=1;C['old' if j in weak else 'new']+=1
  off+=len(rows)
print(mode,C,flush=True);Path('/tmp/r27-'+mode+'.json').write_text(json.dumps(out));Path('/tmp/r27-'+mode+'-stats.json').write_text(json.dumps(C))
