import json,sys,tarfile,hashlib,unicodedata,collections,itertools
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
R=Path(sys.argv[1]); orig=Path(sys.argv[2]); June=Path(sys.argv[3])
P={'may-wordform.json':'aa01daf9b2643306293c2c9321df04bdbc5bc5e41157ae6a0f4eb093b9e99642','may-lemma.json':'3aa1ec00609f515e937737b3b2d521dc8f54bf0a3645021d0e0dd1221fc19525'}
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert all(h(R/p)==v for p,v in P.items())
assert h(orig)=='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
assert h(June)=='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
def j(p):
 return [(int(i),*next(iter(o.items()))) for i,o in json.loads(p.read_bytes(),parse_float=D).items()]
A=j(R/'may-wordform.json');B={w:k for _,w,k in j(R/'may-lemma.json')};J={w:k for _,w,k in j(June)}
mem='deu_mixed-typical_2011_1M/deu_mixed-typical_2011_1M-words.txt';O=[]
with tarfile.open(orig,'r|gz') as f:
 for x in f:
  if x.name!=mem:continue
  O=[(int(i),w,int(k)) for i,w,k in (rb.decode().rstrip('\n').split('\t') for rb in f.extractfile(x))]
  break
rawmass=sum(x[2] for x in O); Om={r:(w,k) for r,w,k in O}
assert len(A)==len(O)-1 and len(A)==510063
af=collections.Counter(); of=collections.Counter()
for _,w,k in A:af[w.lower()]+=k
for _,w,k in O:of[w.lower()]+=k
fmt=lambda k,enum: (D(k)*10**6/enum).quantize(D('1'),rounding=ROUND_HALF_UP)
control=[]
for offset in (0,-1,1):
 consistent=0;direct_count=0; form_agree=0;md=[]
 for i,w,k in A:
  o=Om.get(i+offset)
  if not o:continue
  f,v=o; equal=f==w
  form_agree+=equal
  direct_count+=equal and v==k
  consistent+=equal and fmt(v,rawmass)==k
  if len(md)<4 and equal and fmt(v,rawmass)!=k:md.append([i,w,v,k])
 control.append(dict(offset=offset,exact_form_rank_rows=form_agree,pos_raw_count_agreement=direct_count,whole_archive_normalized_integer_agreement=consistent,examples_nonagreement=md))
# Preserve duplicate rank rows instead of dict collision when comparing original and replayed record bags.
origbag=collections.Counter((w,int(fmt(k,rawmass))) for _,w,k in O)
maybag=collections.Counter((w,k) for _,w,k in A)
watch='sein werden werd groß gross heut heute besonders besonder allerdings allerding findet find verletzung verletz sind ist waren dies ding dingt'.split()
print(json.dumps(dict(authoritative_commits={'may_wordform':'f225974deda3d5d5016615418ed7f373c9dbb1fc','may_lemma':'0ae5fa5e9bf7a2aca069146b14f732038397839b','june_corrected':'4e9ecbdd6bda6a88406e6f0e273fddfdb590d4c9'},inputs={**P,'Leipzig':h(orig),'June':h(June)},raw_total_words=rawmass,archive_raw_rank_rows=len(O),may_raw_rank_rows=len(A),raw_output_identification_by_rank_offsets=control,raw_output_identification_multiset_matches=sum((origbag&maybag).values()),raw_output_multiset_not_in_may=sum((origbag-maybag).values()),may_wordform_mass=sum(af.values()),may_lemma_rows=len(B),may_lemma_positive_rows=sum(v>0 for v in B.values()),may_lemma_printed_ipm_mass=sum(B.values()),june_lemma_rows=len(J),june_lemma_positive_missing_from_may=sum(w not in B or not B[w] for w in J),tracked_changes={w:{'may_printed_IPM':B.get(w),'may_surface_printed_IPM':af[w],'original_raw_count':of[w],'june_corrected_IPM':str(J.get(w))} for w in watch},authoritative_form_mapping_recovered=False),ensure_ascii=False,indent=2,sort_keys=True))
