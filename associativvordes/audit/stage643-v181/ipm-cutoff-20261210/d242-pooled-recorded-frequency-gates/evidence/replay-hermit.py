"""Conservative lexical surface constituent bound in both positive original subtitle corpora."""
import decimal,hashlib,collections,json,sys
from pathlib import Path
C=decimal.Decimal; UP=decimal.ROUND_CEILING
R=Path(sys.argv[1]); A=Path(sys.argv[2])
TOTAL={2016:(534751689,534751778,955213,'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800','e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',868446),
2018:(690871569,734777659,1656996,'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506','f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50',990949)}
def n(w):return ''.join(ch for ch in w.casefold() if ch.isalpha())
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def term(w):return n(w) in {'agency','agencies','agencys'} or n(w).startswith('travelagenc')
x={}
for y,(den,mass,census,hs,ha,rows) in TOTAL.items():
 s=R/f'{y}.txt';file=f'hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json';a=A/file
 assert h(s)==hs and h(a)==ha
 native=[];tot=alpha=0;bad=0;line_num=0
 with s.open('rb') as fp:
  for i,b in enumerate(fp,1):
   try:
    w,v=b.decode('utf-8').rstrip().rsplit(' ',1);v=int(v)
   except (ValueError,UnicodeDecodeError):
    bad+=1;continue
   line_num+=1;tot+=v;alpha+=v if w.isalpha() else 0
   if term(w):native.append([i,w,v,hashlib.sha256(b).hexdigest()])
 assert tot==mass and line_num==census and bad==0,(y,tot,line_num,bad)
 one=C('.000001');approved=json.loads(a.read_bytes(),parse_float=C);assert len(approved)==rows
 inverse_count=0;inverse_mass=0;ah=[]
 for rid,p in approved.items():
  (w,v),=p.items();v=C(v)
  count=(v*den/1000000).quantize(C('1'));inverse_mass+=int(count)
  if (count*1000000/den).quantize(one)==v:inverse_count+=1
  if term(w):ah.append([rid,w,str(v)])
 assert inverse_count>rows*.99
 count=sum(r[2] for r in native);mag=sum(C(v) for _,_,v in ah)
 # Union of source wordforms and the approved display entries is deliberately added,
 # not substituted for a source value. For downstream proof use max of the two full
 # head envelopes: same transcript corpus, no new approved assignment. Also publish sum.
 actual=(C(count)*1000000/den).quantize(one,rounding=UP)
 cap=max(actual,mag); summ=actual+mag
 assert count>0 and any(n(z[1]).startswith('travelagenc') for z in native)
 x[str(y)]=dict(source='en/'+file,raw_sha256=hs,approved_sha256=ha,full_rows=line_num,raw_mass=mass,alpha_mass=alpha,inverse_count=inverse_count,inverse_mass=inverse_mass,
  normative_denominator=den,original_upper_IPM=str(actual),approved_sub_envelope=str(mag),native_reread_rows=native,approved_hits=ah,recorded_IPM_upper=str(cap),extra_conservative_union_IPM=str(summ))
print(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2))
