import os,re,sys,json,zipfile,io,zstandard,hashlib,collections
from pathlib import Path
P=Path('/tmp/d427-resume');z=zipfile.ZipFile(P/'Interal_FR_Stage4_Complete_1425_Recovery_R15.zip');manifest={r['block']:r for r in map(json.loads,z.read('canonical/span-audit-manifest.jsonl').splitlines())};official=json.loads(zipfile.ZipFile(P/'Interal_FR_Mixed_Frequency_R4_validated_experimental.zip').read('frequency-summary.json'));N=official['lexical_denominator'];assert N==49652906
out=collections.defaultdict(list);blocks={}
for f in sorted(P.glob('Interal_FR_tagged_V4_*.zip')):
 ar=zipfile.ZipFile(f)
 for n in ar.namelist():
  if not re.fullmatch(r'blk-\d{5}\.jsonl\.zst',n):continue
  ix=int(n[4:9]);b=ar.read(n);h=hashlib.sha256(b).hexdigest();assert ix not in blocks and manifest[ix]['block_sha256']==h;blocks[ix]=h
  for line in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b))):
   if not any(w in line.lower() for w in (b'nez',b'lune',b'mer')):continue
   row=json.loads(line);tokens=[(w,(parent[0],parent[1])) for sent in row[6] for parent in sent for w in parent[2]]
   for j,(tok,pos) in enumerate(tokens):
    if len(tok)<3:continue
    surf,lem,part=tok[:3]
    if part!='NOUN' or lem not in ('nez','lune','mer'):continue
    left=' '.join(str(v[0][0]) for v in tokens[max(0,j-15):j]);right=' '.join(str(v[0][0]) for v in tokens[j+1:j+16])
    out[lem].append([[ix,row[0],row[1],j,pos[0],pos[1]],left,surf,right])
assert len(blocks)==401
Path('/tmp/interal-classifier-alt/fr-nas-lun-mar.PRIVATE.json').write_text(json.dumps({'N':N,'src':official['source_corpus_sha256'],'blocks':blocks,'hits':out},ensure_ascii=False))
print({k:len(v) for k,v in out.items()})
