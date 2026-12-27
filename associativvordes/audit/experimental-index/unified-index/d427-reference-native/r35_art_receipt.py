"""Recompute the aggregate research receipt, using the current authorized private frames. Never publishes their snippets."""
from pathlib import Path
import math,json,hashlib,io,zstandard
H=Path(__file__).parent
def read(n):return json.loads((H/n).read_text())
def seal(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def rec(l,w,N,M,loss,addr,yes):
 n=len(addr);k=len(yes);assert n==64 and len(set(yes))==k
 z=1.96;p=k/n;lo=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
 floor=(M*lo-loss)*1e6/N;assert floor>3,(l,k,floor)
 return dict(language=l,lemma=w,corpus_N=N,frame_M=M,n=n,positive_k=k,strict_positive_indices=yes,maximum_lost=loss,lower_ipm=floor,address_hash=seal(addr))
e=read('r32-english.PRIVATE.json')['art'];i=read('r32-it-frame.PRIVATE.json');fr=[read(n) for n in ('r32-fr-frame.PRIVATE.json','r32-fr-frame-extension.PRIVATE.json','r35-fr-frame-extra.PRIVATE.json')];frs=sorted(y for d in fr for y in d['hits']['art']);assert len(frs)==2575 and len({tuple(x[1]) for x in frs})==2575
block_hashes={k:v for d in fr for k,v in d['block_hashes'].items()};assert sum(len(d['block_hashes']) for d in fr)==len(block_hashes)==401
ess=[read(n) for n in ('r32-es-frame.PRIVATE.json','r35-es-frame-part2.PRIVATE.json')];essr=[d['hits']['arte'] for d in ess];pool=[]
for d in essr:
 for ix,part,doc,pos,txt in d['sample']:
  addr=[part,doc,pos];pool.append((seal(['R32-ES-scope-v1','arte',*addr]),addr))
esaddr=[x[1] for x in sorted(pool)[:64]]
rows=[
rec('en','art',50335501,2505,e['max_loss'],[x[1:4] for x in e['sample']],[7,23,24,30,32,43,48,52,54,55,62]),
rec('fr','art',49652906,len(frs),0,[x[1] for x in frs[:64]],[3,7,14,16,21,23,24,26,36,37,41,50,59,62]),
rec('es','arte',265920911,sum(d['M'] for d in essr),0,esaddr,[4,17,19,26,50,56,60]),
rec('it','arte',54662045,len(i['hits']['arte']),0,[x[1] for x in i['hits']['arte'][:64]],[2,14,24,33,40,46,55,56,57,58,59,62])]
fn=H/'Interal_DE_Mixed_R8_full_global.lemma_pos_ipm6.jsonl.zst';assert hashlib.file_digest(fn.open('rb'),'sha256').hexdigest()=='f8219d5c2e681f0759c315f32129fe506f0d8c0d2f3355bb5f7b87ee1df2df00'
de={}
for j,l in enumerate(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fn.open('rb')))):
 r=json.loads(l)
 if not j:assert r[1]['denominator']==46159444
 elif r[1]=='NOUN' and r[0] in ('Art','art','Artothek','Kunst','Artbook'):de[r[0]]=[r[2],r[3],j+1]
assert de['Artothek'][:2]==[1,'0.021664'] and de['Art'][:2]==[13198,'285.921988']
out={'target':'02743547-n','source_label':'artem = acc. sing. of Latin ars, gen. artis','english_corpus_digest':'c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a','italian_source_digest':i['sha256'],'french_source_digest':fr[0]['source_corpus_sha256'],'french_401_manifest_verified_blocks':block_hashes,'spanish_source_part_sha256':[d['source'] for d in ess],'scope_floors':rows,'german_mixed_r8_lemma_pos_digest':'f8219d5c2e681f0759c315f32129fe506f0d8c0d2f3355bb5f7b87ee1df2df00','german_lexical_counts_not_sense_counts':de}
(H/'r35-art-proof.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print([(r['language'],r['lower_ipm']) for r in rows])
