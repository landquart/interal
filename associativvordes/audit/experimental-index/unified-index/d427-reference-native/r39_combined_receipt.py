"""Generate aggregate-only receipts for two exact targets, 14 separate N/V scope estimates; no corpus snippets."""
import collections,pathlib,math,hashlib,json
H=pathlib.Path(__file__).parent
def read(n):return json.loads((H/n).read_text())
def seal(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
raw={l:read('r39-'+l+'.PRIVATE.json') for l in ('en','fr','es','it')}
vote='00183505-n';sale='02242464-v'
panel=[
(vote,'en','vote','N',[0,4,6,8,13,14,16,17,18,45,49,50,52,53,57,59,61,62,63]),
(vote,'en','vote','V',[2,3,5,10,11,12,15,44,46,47,51,54,55,58,60]),
(vote,'fr','vote','N',[1,2,3,4,7,8,10,12,13,14,15,16,18,20,21]),
(vote,'fr','voter','V',[0,1,2,3,4,5,7,8,9,10,11,13]),
(vote,'es','voto','N',[0,1,2,3,4,5,6,7,11,12,14,15,16,19,20,23,24,25,26,27,28,29,31,32,34]),
(vote,'es','votar','V',[0,1,2,3,5,6,8,10,12,14,15,16]),
(vote,'it','voto','N',[1,3,4,5,6,8,9,10,12,13,14,15,16,17]),
(vote,'it','votare','V',[5,6,7,11,12]),
(sale,'fr','vente','N',[0,2,5,6,8,9,11,12,13,14,15,16,17,18,20,21,22,23,24]),
(sale,'fr','vendre','V',[0,2,4,5,6,7,8,9,10,11,12,13,15,16,17,18,21]),
(sale,'es','venta','N',[4,6,7,11,12,13,15,16,17,18,23,24,27,28,30,31,33,34]),
(sale,'es','vender','V',[0,1,2,3,4,6,7,9,10,11,12,13,14,15,16,17]),
(sale,'it','vendita','N',[0,2,3,5,6,10,11,12,13,14,15,16,17]),
(sale,'it','vendere','V',[0,1,3,4,5,6,7,8,9,10,12,13,14,15,16,17])]
rows=[]
for target,l,w,pos,yes in panel:
 x=raw[l];a=x['hits'][w];M,N,loss=a['M'],x['N'],a['loss'];samples=a['sample'];assert len(samples)==64 and len(set(yes))==len(yes);k=len(yes);n=64;p=k/n;z=1.96;low=(M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)-loss)*1e6/N;threshold={'V':0.5,'N':3}[pos];assert low>=threshold,(target,l,w,low)
 rows.append(dict(target=target,language=l,word=w,pos=pos,N=N,M=M,n=n,k=k,positive_indices=yes,maximum_lost=loss,lower_ipm=low,threshold=threshold,source_sha=x['source'],address_hash=seal([s[1:-1] for s in samples])))
q=read('r39-vend-addresses.local.json');r=read('r38-resource-evidence.json');keys=['en:vend','en:vendue','en:vendor','de:vending','de:verkaufen','ru:вендинг','ru:венд','ru:вендор','ru:продажа','ru:продавать'];extra={k:q[k][0] for k in keys}
assert max(float(v) for _,v in extra['en:vend']['positive_ipm'])==2.270703
out={'rows':rows,'french_blocks_verified':raw['fr']['block_hashes'],'vend_lexical_addresses':extra,'vote_lexical_addresses':r['frequency_receipts'],'verified_r38_ud_sources':['UDer1.1:ru-DeriNetRU','UDer1.1:ru-DerivBaseRU','GLeMM2'],'english_emc_pos_witness':{'vend:VERB':[3,0.059600],'vending:NOUN':[69,1.370802],'vendor:NOUN':[766,15.217889]},'source_note':'Search catalog IPM is all readings; published floors are for one POS and target, not a sum or an association score.'}
(H/'r39-two-family-evidence.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print([(x['language'],x['word'],x['pos'],round(x['lower_ipm'],4)) for x in rows])
