"""Reproduce the complete original-to-v8 Russian subtitles wordform input."""
import json,re,hashlib,collections,csv,sys
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
raw,ap,log,o=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={k:sha(p) for k,p in [('source',raw),('historical_wordform_input',ap),('historical_exclusions',log)]}
assert pins['source']=='32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30'
assert pins['historical_wordform_input']=='0c32a6cef82a8126b5664c37098b56561973a10af8998923de2d14de2b412762'
a=collections.Counter()
for i,r in enumerate(raw.open(encoding='utf-8',errors='ignore'),1):
 w,n=r.strip().rsplit(maxsplit=1);w=w.lower().strip()
 if not w.isalpha() or len(w)>45:continue
 a[w]+=int(n)
den=sum(a.values()); assert (i,len(a),den)==(1423050,1224469,152944432)
p=re.compile(r'[а-яё]+\Z')
removed={r['normalized_token']: D(r['ipm']) for r in csv.DictReader(log.open(),delimiter='\t')}
ipm=lambda n:(D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
assert len(removed)==2314 and all(ipm(a[w])==v for w,v in removed.items())
obs={w:ipm(n) for w,n in a.items() if p.fullmatch(w) and w not in removed and not re.search(r'(.)\1{4}',w)}
assert len(obs)==1048207
ranked=sorted(obs.items(),key=lambda z:(-z[1],z[0]))
fresh=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {p:.6f}\n  }}' for i,(w,p) in enumerate(ranked,1))+'\n}\n').encode()
assert fresh==ap.read_bytes()
out={'schema':'stage643-ru-hermit-v8-wordforms-fully-replayed/1','pins':pins,'raw_rows':i,'initial_denominator':den,'original_exclusion_IPMs_verified':len(removed),'wordform_entries':len(obs),'byte_parity_with_original_intermediate':True}
o.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
