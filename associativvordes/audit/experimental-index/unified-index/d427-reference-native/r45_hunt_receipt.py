"""Generate aggregate-only deterministic receipts; needs privately authorized r39-fr.PRIVATE.json, r39-es.PRIVATE.json and r44-it.PRIVATE.json."""
from pathlib import Path
import math,json,hashlib
H=Path(__file__).parent
seal=lambda x:hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
raw={l:json.loads((H/fn).read_text()) for l,fn in [('fr','r39-fr.PRIVATE.json'),('es','r39-es.PRIVATE.json'),('it','r44-it.PRIVATE.json')]}
labels=[
('fr','chasse','chasse','N',[1,3,4,6,7,10,11,12,16,18,19,21,23,24,25,26,28,30,31,32,33,35,39,41,43,45,47,48,49,50,52,53,56,62,63]),
('fr','chasser','chasser','V',[11,14,19,22,24,25,29,35,37,51,55,62,63]),
('it','cacciaN','caccia','N',[2,6,9,11,19,21,23,35,38,39,42,50,65,77,79,83,88,92,95]),
('it','cacciareVerbOnly','cacciare','V',[3,10,42,43,47,48,55,64,71]),
('es','cazar','caza','N',[2,5,11,12,14,22,25,28,30,31,33,40,41,48,49,51,54,55]),
('es','cazar','cazar','V',[15,26,27,35,42,45,50])]
rows=[]
for l,frame,w,pos,yes in labels:
 r=raw[l];a=r['hits'][frame];n=len(a['sample']);N,M=r['N'],a['M'];k=len(yes);assert len(set(yes))==k
 p=k/n;z=1.96;low=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*M*1e6/N
 rows.append(dict(language=l,frame_name=frame,lemma=w,pos=pos,N=N,M=M,n=n,positive_indices=yes,k=k,min_scope_ipm=low,threshold={'N':3,'V':0.5}[pos],source_sha=r['source'],addresses_sha=seal([s[1:-1] for s in a['sample']])))
assert all((x['min_scope_ipm']>=x['threshold'])==(x['language']!='es') for x in rows)
out={'rows':rows,'scope':'01143838-v: animal hunting for food/sport; noun activity and verb separate. No fighter jets, manhunts, figurative job hunts, dispelling, expulsion or verb/noun homographs counted. The floor is conservative, not a point estimate of lemma IPM.','frames':{'fr':'401 hash-verified FINAL FMC blocks R39; total official denominator','es':'Spanish part 1: one token per document and full two-part denominator R39. A below-threshold floor is not an upper bound.','it':'Full known raw INC; all tokens at stated surface regexes before POS/semantic review; deterministic 96-token independent sample per frame. See r44_italian_scope_frame.py.'},'R19_original_branch':{'fr':849,'es':15541,'it':1466},'R19_only_daughter':'10193026-n'}
(H/'r45-hunt-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print([(x['language'],x['lemma'],round(x['min_scope_ipm'],4)) for x in rows])
