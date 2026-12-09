"""Reproduce the 133,124 exact approved ukWaC bucket counts and audit min100."""
import sys,json,collections,decimal,hashlib,unicodedata,re
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from read_public_7z import member_bytes
raw,ap,out=map(Path,sys.argv[2:])
D=decimal.Decimal; den=1146309487; Q=10**12
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
rawsha=sha(raw); appsha=sha(ap)
assert (rawsha,appsha)==('1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c','3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289')
approved={w:(int(v*10**6)*den+Q//2)//Q for row in json.load(open(ap),parse_float=D).values() for w,v in row.items()}
assert len(approved)==208732 and sum(approved.values())==den and min(approved.values())==100
counts=collections.Counter(); target_rows=collections.defaultdict(list);rest=b''; nr=nt=0; body=hashlib.sha256()
P=' \t\n\r.,;:!?()[]{}<>"«»`'
valid=re.compile(r"[a-zäöüß]+(?:[-'][a-zäöüß]+)*\Z")
repeat=re.compile(r"([aeiouäöüh])\1\1|^www")
families={
 'extraordinär':{'extraordinär','extraordinaer','extra-ordinär','extra-ordinaer','extraordinäre','extraordinären','extraordinärer','extraordinäres','extraordinärem'},
 'ordinär':{'ordinär','ordinaer','ordinäre','ordinären','ordinärer','ordinäres','ordinärem'},
 'mirakelfrucht':{'mirakelfrucht','mirakelfrüchte','mirakelfruechte','mirakel-frucht','mirakel-früchte','mirakel-fruechte'},
 'präposition':{'präposition','präpositionen','praeposition','praepositionen'},
 'absolutzahlung':{'absolutzahlung','absolutzahlungen','absolut-zahlung','absolut-zahlungen'},
 'kontextsensitiv':{'kontextsensitiv','kontext-sensitive','kontext-sensitiv','kontextsensitive','kontextsensitiven','kontextsensitiver','kontextsensitives','kontextsensitivem'},
}
targets=set.union(*families.values())
for c in member_bytes(raw):
 body.update(c)
 lines=(rest+c).split(b'\n');rest=lines.pop()
 for line in lines:
  p,b=line.rstrip(b'\r').split(b'\t',1); n=int(p);nr+=1;nt+=n
  w=b.decode('latin1');v=w.lower()
  if not v.isascii():v=unicodedata.normalize('NFKC',v)
  x=v.strip().strip(P)
  if (x in targets):target_rows[x].append([nr,w,n])
  if n==1 and x.count('-')>=3:continue
  if x.startswith('ü') and not x.startswith(('üb','üpp')):continue
  if x.count('-')>=2 and sum(len(y)==1 for y in x.split('-'))>=2:continue
  if valid.fullmatch(x) and (len(x)>1) and x.count('-')<=3 and x.count("'")<=2 and len(x)<=42 and not repeat.search(x):
   counts[x]+=n
assert not rest.strip() and (nr,nt,body.hexdigest())==(14793403,1627169557,'0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d')
diff={w:[n,counts[w]] for w,n in approved.items() if counts[w]!=n}
assert not diff
ranked=sorted(((w,n) for w,n in counts.items() if n>=100),key=lambda x:(-x[1],x[0]))
extras={w:n for w,n in ranked if w not in approved}
pair_digest=hashlib.sha256(''.join(f'{w}\t{counts[w]}\n' for w in sorted(approved)).encode()).hexdigest()
assert not extras and len(ranked)==len(approved)
assert sum(n for _,n in ranked)==den
def row(i,w,n):
 f=(D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=decimal.ROUND_HALF_UP)
 return f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {f:.6f}\n  }}'
fresh=('{\n'+',\n'.join(row(i,w,n) for i,(w,n) in enumerate(ranked,1))+'\n}\n').encode()
freshsha=hashlib.sha256(fresh).hexdigest()
assert fresh==ap.read_bytes() and freshsha==appsha
def upper(n):return str((D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=decimal.ROUND_CEILING))
o={'schema':'stage643-v181-dewac-original-numeric-replay/1','original_archive_sha256':rawsha,'approved_sha256':appsha,
   'raw_rows':nr,'raw_total_tokens':nt,'approved_rows':len(approved),'reproduced_approved_rows':len(approved)-len(diff),
   'approved_denominator':den,'full_original_approved_json_byte_parity':fresh==ap.read_bytes(),'fresh_ranked_dataset_sha256':freshsha,'sorted_approved_integer_count_vector_sha256':pair_digest,'difference':diff,'eligibility_candidate_rows_min100':len(ranked),
   'eligibility_extra_rows_min100':len(extras),'eligibility_extras_first_150':dict(list(extras.items())[:150]),'eligibility_complete':not extras,
   'targets':{k:{w:{'count':sum(x[2] for x in target_rows[w]),'row_loci':target_rows[w],'matching_approved_row':w in approved} for w in sorted(v)} for k,v in sorted(families.items())},

   'all_named_IPM_upper':{k:upper(sum(r[2] for w in ws for r in target_rows[w])) for k,ws in sorted(families.items())},
   'typed_lexeme_points_inferred':0,'canonical_frequency_written':False,'canonical_ranking_written':False}
out.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
