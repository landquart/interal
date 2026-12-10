"""One exact raw German source pass, only natural adjacent seams and exact tokens."""
import collections,hashlib,importlib.util,json,re,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
src,clean,module=map(Path,sys.argv[1:])
Z=importlib.util.spec_from_file_location('z',module); z=importlib.util.module_from_spec(Z);Z.loader.exec_module(z)
def H(x):return hashlib.sha256(x).hexdigest()
def norm(s):return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
assert H(src.read_bytes())=='1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c'
assert H(clean.read_bytes())=='3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289'
cfg={
 'Partizipialkonstruktion':('partizipialkonstrukt','partizipial'),
 'Konstruktionswerkstoff':('konstruktionswerkstoff','konstruktions'),
 'metakognitiv':('metakognit','meta'),
 'Koordinationsstörung':('koordinationsstor','koordinations'),
 'Koordinationszahl':('koordinationszahl','koordinations'),
}
eq={'partizipial','konstruktions','meta','koordinations'}
tags=tuple(sorted({q for zz in cfg.values() for q in zz}))
regex=re.compile('|'.join(tags));found={x:[] for x in tags};n=mass=0;h=hashlib.sha256();tail=b''
match=lambda x,s: x==s if x in eq else x in s
for chunk in z.member_bytes(src):
 h.update(chunk);lines=(tail+chunk).split(b'\n');tail=lines.pop()
 for line in lines:
  a,b=line.removesuffix(b'\r').split(b'\t',1); n+=1; q=int(a); mass+=q
  w=b.decode('latin1')
  try:w2=b.decode('utf-8')
  except UnicodeDecodeError:w2=w
  strings={norm(w),norm(w2)}
  if not any(regex.search(k) for k in strings):continue
  for x in tags:
   if any(match(x,k) for k in strings):found[x].append([n,w,q,H(line+b'\n')])
assert not tail and n==14793403 and mass==1627169557 and h.hexdigest()=='0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'
C=json.loads(clean.read_bytes(),parse_float=D);den=1146309487;assert len(C)==208732
scores={};columns={x:[] for x in tags};inv=0;ipm=lambda q:(D(q)*1000000/den).quantize(D('.000000001'),rounding=ROUND_CEILING)
for rk,cell in C.items():
 (w,f),=cell.items();k=norm(w)
 q=int((f*den/1000000).quantize(D('1')));assert (D(q)*1000000/den).quantize(D('.000001'))==f
 inv+=q
 for x in tags:
  if match(x,k):columns[x].append([rk,w,q,str(f)])
assert inv==den
for w,zz in cfg.items():
 shell,left=zz
 vals={x:[sum(y[2] for y in found[x]),sum(y[2] for y in columns[x])] for x in zz}
 cap_n=sum(sum(x) for x in vals.values())
 scores[w]=dict(term_envelopes=vals,exact_whole_and_compound_seam=zz,deduplicated_source_mass_not_assumed=True,web_IPM_upper=str(ipm(cap_n)),broad_web_tokens=cap_n,
                raw_rows={k:found[k] for k in zz},approved_rows={k:columns[k] for k in zz})
print(json.dumps(dict(preimage_sha256=H(src.read_bytes()),cleaned_sha256=H(clean.read_bytes()),source_rows=n,source_mass=mass,denominator=den,
    all_approved_rows_inverse_roundtrip_exact=True,scores=scores),ensure_ascii=False,sort_keys=True,indent=2))
