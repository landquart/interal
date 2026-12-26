"""Private accepted FMC source only. Freeze noun frames & physical cues before reading examples."""
import hashlib,json,sys,zipfile,pathlib,io,re,zstandard as z
A=pathlib.Path(sys.argv[1]);P=pathlib.Path(sys.argv[2]);fn=A/'fr/fr_mixed_46124167.jsonl.zst';assert hashlib.file_digest(fn.open('rb'),'sha256').hexdigest()=='a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4'
Z=zipfile.ZipFile(next((A/'fr').glob('*R4_final*')));ex={o['id'] for o in json.loads(Z.read('native/C03-three-exclusions.json'))}
for name in ('native/patches.jsonl','native/context_mask.jsonl'):ex.update(json.loads(b)['doc_id'] for b in Z.open(name))
Z=zipfile.ZipFile(next((A/'fr').glob('*checkpoint_1425*')));ex.update(json.loads(b)[0] for b in io.BufferedReader(z.ZstdDecompressor().stream_reader(Z.open('inputs/fr-source-tech-r1/fr_technical_spans.jsonl.zst'))))
pat=re.compile(r"\b(?:l['’]|un\s+|des\s+|les\s+|cet\s+|deux\s+|plusieurs\s+|ces\s+|chaque\s+)(atomes?)\b",re.I);cue=re.compile(r'quanti|chimi|moléc|électron|neutron|proton|noyau|noyaux|carbon|hydrog|oxyg|physiq|liaison|particul|énergie|énergé|cristal',re.I);rs=[]
for line in io.BufferedReader(z.ZstdDecompressor().stream_reader(fn.open('rb'))):
 if b'atom' not in line.lower():continue
 v=json.loads(line);s=v['text'];doc=v['id']
 if doc in ex:continue
 for m in pat.finditer(s):
  a,b=m.span(1);ctx=s[max(a-100,0):a]+' ['+s[a:b]+'] '+s[b:b+105]
  if cue.search(ctx):rs.append([doc,a,ctx])
assert len(rs)==len({(d,a) for d,a,s in rs})
rs.sort(key=lambda x:hashlib.sha256(f'D427-atom-FMC-01|{x[0]}|{x[1]}'.encode()).digest());print(len(rs));P.write_text(json.dumps(dict(M=len(rs),sample=rs[:60]),ensure_ascii=False))
