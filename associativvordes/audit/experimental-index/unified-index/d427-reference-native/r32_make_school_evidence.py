"""Generate aggregate-only proof from private frames. Unique linguistic positives; all other sampled contexts conservatively treated as failures. No raw text exported."""
import pathlib,json,hashlib,math
P=pathlib.Path('.')
def load(p):return json.loads((P/p).read_bytes())
E=load('r32-english.PRIVATE.json');I=load('r32-it-frame.PRIVATE.json');a=load('r32-fr-frame.PRIVATE.json');b=load('r32-fr-frame-extension.PRIVATE.json')
assert not set(a['block_hashes'])&set(b['block_hashes'])
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
it=I['hits']['scuola'];fr=sorted(a['hits']['école']+b['hits']['école']);assert len({tuple(x[1]) for x in it})==len(it)==8690 and len({tuple(x[1]) for x in fr})==len(fr)==2380
records=[
('08276720-n','en','school','EMC',50335501,5509,21,[1,4,6,13,14,15,16,19,20,22,26,28,30,31,35], [x[1:4] for x in E['school']['sample']]),
('08276720-n','it','scuola','INC',54662045,8690,0,[3,5,7,10,11,15,17,22,25,26,27,28,35,36,40,42,47,51,55,56,62],[x[1] for x in it[:64]]),
('08276720-n','fr','école','FMC',49652906,2380,0,[0,1,5,7,8,13,15,17,23,25,31,35,36,39],[x[1] for x in fr[:64]]),
('04146050-n','it','scuola','INC',54662045,8690,0,[4,13,30,39,41,52,63],[x[1] for x in it[:64]])]
es=load('r32-es-frame.PRIVATE.json');v=es['hits']['escuela'];assert es['source']=='f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728' and v['M']==12507
records.append(('08276720-n','es','escuela','FineWeb2_ES_part1_only_full_denominator',265920911,12507,0,[0,1,5,8,11,13,14,15,16,20,21,23,25,28,29,33,34,35,36,37,47,48,55,57],[x[1:4] for x in v['sample']]))
pub=[]
for target,l,w,cor,N,M,loss,idx,addr in records:
 n=len(addr);k=len(idx);assert n==64 and len(set(idx))==k
 phat=k/n;z=1.96;low=(phat+z*z/(2*n)-z*math.sqrt(phat*(1-phat)/n+z*z/(4*n*n)))/(1+z*z/n)
 lower=(M*low-loss)*1e6/N;assert lower>=3
 pub.append(dict(target=target,language=l,lemma=w,corpus=cor,N=N,frame_M=M,sample_n=n,strictly_confirmed=k,confirmed_indices=idx,max_possible_loss=loss,address_hash=digest(addr),lower_ipm=lower))
out=dict(rows=pub,spanish_source_part1_sha256=es['source'],spanish_part1_document_count=es['document_count'],english_raw_sha256='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a',english_clean_manifest='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4',italian_exact_raw_sha256=I['sha256'],italian_stage8_check=I['original_current_receipt'],french_global_source_sha256=a['source_corpus_sha256'],french_209_verified_block_hashes={**a['block_hashes'],**b['block_hashes']})
P.joinpath('r32-school-proof.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print([(r['language'],r['target'],r['lower_ipm']) for r in pub])
