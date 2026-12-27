"""Private contextual inputs; publish only address hashes, selected labels and aggregate lower bounds."""
import json,hashlib,math
from pathlib import Path
ls=[('fr','art','00933420-n','r48-fr-complete.PRIVATE.json',[16,34,38,45,47,55,59]),('fr','art','05638987-n','r48-fr-complete.PRIVATE.json',[0,5,14,15,39,41,43,52]),('it','arte','00933420-n','r44-it.PRIVATE.json',[2,6,10,24,28,38,39,45,50,64,76])]
rows=[]
for l,w,t,fn,ys in ls:
 data=json.load(open(fn));d=data['hits'][w if l=='fr' else 'arteN'];a=d['sample'];M,N,n,k=d['M'],data['N'],len(a),len(ys);v=k/n;z=1.96;low=M*(v+z*z/(2*n)-z*math.sqrt(v*(1-v)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/N;assert low>=3
 rows.append(dict(language=l,word=w,target=t,N=N,M=M,n=n,positive_indices=ys,min_scope_ipm=low,source=data['source'],address_sha=hashlib.sha256(json.dumps([r[1:-1] for r in a],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()))
Path('r57-art-scopes-evidence.json').write_text(json.dumps(rows,sort_keys=True,ensure_ascii=False,indent=2)+'\n');print([(q['language'],q['target'],q['min_scope_ipm']) for q in rows])
