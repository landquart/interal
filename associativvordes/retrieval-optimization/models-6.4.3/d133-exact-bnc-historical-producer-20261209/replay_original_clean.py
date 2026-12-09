"""Reproduce the BNC-clean2 intermediate frequency source before spaCy."""
import collections,re,json,csv,hashlib,sys
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
src,report,expected,out=map(Path,sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src)=='5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e'
assert sha(expected)=='f50463023d1105ae3db30e6c20d95a762ab0d38812353b3a36582bd79c40075c'
noise=collections.defaultdict(set)
for s in report.read_text().splitlines()[1:]:
 a,x,*_=s.split('\t');noise[a].add(x.lower())
orig=collections.Counter();filtered=collections.Counter(); total=0
for ln,r in enumerate(src.read_text('ascii').splitlines(),1):
 w,f,*_=r.split('\t');w=w.strip().lower();f=int(f);total+=f
 if w in noise['html_entity_word']: why='html_entity_word'
 elif w in noise['contraction_fragment']:why='contraction_fragment'
 elif any(x.isdigit() for x in w):why='contains_digit'
 elif len(w)==1 and w not in ('a','i'):why='one_char_noise'
 elif 'xxx' in w or w=='xx':why='placeholder_x_noise'
 elif re.search(r'([aeiou])\1\1',w):why='stretched_vowel_noise'
 else:orig[w]+=f;continue
 filtered[why]+=1
assert (ln,total)==(109083,104104424)
ls=sorted(orig.items(),key=lambda z:(-z[1],z[0]));den=sum(orig.values())
assert len(ls)==105936 and den==95796123,(len(ls),den,filtered)
def ipm(n):return (D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
f=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n):.6f}\n  }}' for i,(w,n) in enumerate(ls,1))+'\n}\n').encode()
p=expected.read_bytes()
assert f==p, (len(f),len(p))
out.write_text(json.dumps({'raw_sha256':sha(src),'historic_intermediate_sha256':sha(expected),
 'raw_rows':ln,'raw_tokens':total,'known_cleaning_classes':dict(filtered),
 'cleaned_rows':len(ls),'cleaned_denominator':den,'byte_parity':True,
 'wordform_IPM_is_not_annotated_lemma_or_sense':True},ensure_ascii=False,indent=2,sort_keys=True)+'\n')
