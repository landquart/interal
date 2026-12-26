"""One shared fixed 1200-part (not a new corpus) sample for source-certified POS of active candidates.
Conservative bound uses *whole* INC denominator; superseded and edited addresses excluded.
"""
import sys,os,hashlib,pathlib,collections,json,re
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);os.chdir(root)
ws=('notte','mare','muro','luna','urbe','femore','cerebro','naso','atomo','linea')
q={x:'NOUN' for x in ws};g={'Q':q}
s=pathlib.Path('inc_expand.py').read_text();exec(s[:s.index('old=set')]+s[s.index('final='):s.index('K=12;')],g)
rx=re.compile(b'","(?:'+b'|'.join(w.encode() for w in ws)+b')","NOUN"');h=collections.defaultdict(list);seen=set()
for i in range(1200):
 b=g['z'].read('stage3_nocharlm/parts/%05d.zst'%i);assert hashlib.sha256(b).hexdigest()==g['v'][i]
 for line in g['zs'].ZstdDecompressor().decompress(b).splitlines():
  if not rx.search(line):continue
  doc,sents=json.loads(line)
  for sent in sents:
   for j,(a,b,parts) in enumerate(sent):
    if len(parts)!=1 or (doc,a) in g['EX']:continue
    surf,w,pos,_=parts[0]
    if w not in q or not surf.islower() or (w,pos,surf) not in g['accept']:continue
    assert (doc,a) not in seen;seen.add((doc,a))
    ctx=' '.join('['+surf+']' if k==j else '/'.join(z[0] for z in tk[2]) for k,tk in enumerate(sent) if abs(k-j)<=14)
    h[w].append([doc,a,ctx])
r={}
for w,rows in h.items():
 rows.sort(key=lambda v:hashlib.sha256(f'D427-r7-predeclared-INC|{w}|{v[0]}|{v[1]}'.encode()).digest());r[w]={'M':len(rows),'sample':rows[:60]}
with out.open('x') as f:json.dump(r,f,ensure_ascii=False)
print('fixed_blocks=1200',[(w,x['M']) for w,x in r.items()],flush=True)
