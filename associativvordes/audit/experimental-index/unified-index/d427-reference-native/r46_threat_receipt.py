"""Private release receipt builder; reads authorized R39 evidence frames, WordNet/MorphyNet originals, and verified public English corpus blocks. No raw texts in output."""
import pathlib,json,hashlib,zipfile,math
from pathlib import Path
H=Path(__file__).parent
seal=lambda x:hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
labels=[('fr','menacer','menacer','V',[1,50,55,57]),('es','amenazar','amenazar','V',[1,3,8,16,39,46]),('es','amenazar','amenaza','N',[4,5,13,28,34,41,52,54,55]),('it','minacciare','minacciare','V',[11,24,46,57]),('it','minacciare','minaccia','N',[20,21,22,26,30,60])]
rs=[]
for l,f,w,pos,ys in labels:
 r=json.loads((H/('r39-'+l+'.PRIVATE.json')).read_text());d=r['hits'][f];a=d['sample'];n=len(a);M,N,loss=d['M'],r['N'],d['loss'];k=len(ys);z=1.96;p=k/n
 lower=(M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)-loss)*1e6/N
 rs.append(dict(lang=l,word=w,pos=pos,N=N,M=M,n=n,k=k,positive_indices=ys,min_scope_ipm=lower,source_sha=r['source'],address_sha=seal([q[1:-1] for q in a])))
lines={}
for l,ix in [('eng',219170),('fra',961),('spa',1480),('ita',45033)]:
 row=(H/(l+'.derivational.v1.tsv')).read_bytes().splitlines()[ix-1];lines[l]=dict(line=ix,sha=hashlib.sha256(row).hexdigest(),fields=row.decode().split('\t'))
z=zipfile.ZipFile(H/'wordnet.zip')
wn={}
for s,p in [('14543231','noun'),('02697120','verb')]:
 raw=next(x for x in z.read('wordnet/data.'+p).splitlines() if x.startswith(s.encode()+b' '));wn[s]=hashlib.sha256(raw).hexdigest()
assert '14543231' in next(x for x in z.read('wordnet/data.verb').decode().splitlines() if x.startswith('02697120 '))
a=json.loads((H/'r46-threat-addresses.local.json').read_text());addr={w:a['en:'+w][0] for w in ('menace','menacing','minatory')}
out={'scope':rs,'morphynet':lines,'wordnet':wn,'english_positive_lemma_address':addr,'distinction':'Corpus minima are for attested derived national forms, not primary admissions. Do not equate minute/minimum, mine, mina or unrelated less with the family for a source of danger.'}
(H/'r46-threat-evidence.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print([(q['word'],round(q['min_scope_ipm'],4)) for q in rs])
