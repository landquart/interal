"""Reproduce the byte-identical historical RNC/Sharoff source JSON."""
import collections,re,json,lzma,zipfile,sys,hashlib
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
src,zip_in,approved,dst=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawsha=sha(src);arcsha=sha(zip_in);appsha=sha(approved)
assert (rawsha,arcsha,appsha)==('5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827','3d792549f9ab01b55175cc27f40051393c43b0b4f2d9ddb8815fd4351bba687f','c832651af893bba8ec251af4c18991c2da609850590d66bf8025d077b48911c2')
pat=re.compile(r'[а-яё]+(?:-[а-яё]+)*\Z')
counts=collections.Counter(); bytag=collections.Counter(); n=total=0
with lzma.open(src,'rt',encoding='utf-8') as f:
 for n,line in enumerate(f,1):
  r,k,*_=line.rstrip('\r\n').split('\t');q=int(k);total+=q
  w,sep,t=r.lower().rpartition('_');w=w.strip()
  if sep and t and pat.fullmatch(w):counts[w]+=q;bytag[t]+=1
assert (n,total)==(55425,66577252)
ls=sorted(counts.items(),key=lambda z:(-z[1],z[0]));den=sum(counts.values())
assert len(ls)==52379 and den==64241339,(len(ls),den,bytag)
def ipm(n):return (D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
f=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n):.6f}\n  }}' for i,(w,n) in enumerate(ls,1))+'\n}\n').encode()
p=approved.read_bytes()
with zipfile.ZipFile(zip_in) as z:
 hist=z.read('rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json')
assert f==p==hist,(len(f),len(p))
out={'schema':'stage643-rnc-original-source-full-byte-replay/1','original_sha256':rawsha,'historic_bundle_sha256':arcsha,
 'approved_source_sha256':appsha,'raw_rows':n,'raw_frequency':total,'denominator':den,'approved_entries':len(ls),'original_tag_rows':dict(bytag),
 'byte_parity_with_approved_and_historical':True,'exact_lexeme_points_inferred':0,'canonical_frequency_changed':False}
dst.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
