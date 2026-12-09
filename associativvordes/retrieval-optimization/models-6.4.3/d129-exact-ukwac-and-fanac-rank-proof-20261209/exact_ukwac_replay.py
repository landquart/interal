"""Reproduce the 133,124 exact approved ukWaC bucket counts and audit min100."""
import sys,json,collections,decimal,hashlib,unicodedata,re
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from read_public_7z import member_bytes
raw,ap,out=map(Path,sys.argv[2:])
D=decimal.Decimal; den=1774340186; Q=10**12
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
rawsha=sha(raw); appsha=sha(ap)
assert (rawsha,appsha)==('d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4','4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b')
approved={w:(int(v*10**6)*den+Q//2)//Q for row in json.load(open(ap),parse_float=D).values() for w,v in row.items()}
assert len(approved)==133124 and sum(approved.values())==den and min(approved.values())==100
counts=collections.Counter(); target_rows=collections.defaultdict(list);rest=b''; nr=nt=0; body=hashlib.sha256()
P=' \t\n\r.,;:!?()[]{}<>"«»`'
valid=re.compile(r"[a-z]+(?:[-'][a-z]+)*\Z")
repeat=re.compile(r"([aeiouy])\1\1|^www|xxx|n't$")
families={'fanac':{'fanac','fanacs','fan-ac','fan-acs','fanaced','fanacing','fan-aced','fan-acing','fannac','fannacs','fannaced','fannacing'},
          'anime':{'anime','animes','animé','animés','animation','animations'},
          'undercurrent':{'undercurrent','undercurrents','under-current','under-currents'}}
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
  if valid.fullmatch(x) and (len(x)>1 or x in {'a','i'}) and x.count('-')<=3 and x.count("'")<=2 and len(x)<=36 and not repeat.search(x):
   counts[x]+=n
assert not rest.strip() and (nr,nt,body.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
diff={w:[n,counts[w]] for w,n in approved.items() if counts[w]!=n}
assert not diff,diff
ranked=sorted(((w,n) for w,n in counts.items() if n>=100),key=lambda x:(-x[1],x[0]))
extras={w:n for w,n in ranked if w not in approved}
pair_digest=hashlib.sha256(''.join(f'{w}\t{counts[w]}\n' for w in sorted(approved)).encode()).hexdigest()
assert not extras and len(ranked)==len(approved)
assert sum(n for _,n in ranked)==den
def row(i,w,n):
 f=(D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=decimal.ROUND_HALF_UP)
 return f'  "{i}": {{\n    {json.dumps(w)}: {f:.6f}\n  }}'
fresh=('{\n'+',\n'.join(row(i,w,n) for i,(w,n) in enumerate(ranked,1))+'\n}\n').encode()
freshsha=hashlib.sha256(fresh).hexdigest()
assert fresh==ap.read_bytes() and freshsha==appsha
def upper(n):return str((D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=decimal.ROUND_CEILING))
o={'schema':'stage643-v181-ukwac-original-numeric-replay/1','original_archive_sha256':rawsha,'approved_sha256':appsha,
   'raw_rows':nr,'raw_total_tokens':nt,'approved_rows':len(approved),'reproduced_approved_rows':len(approved)-len(diff),
   'approved_denominator':den,'full_original_approved_json_byte_parity':True,'fresh_ranked_dataset_sha256':freshsha,'sorted_approved_integer_count_vector_sha256':pair_digest,'difference':diff,'eligibility_candidate_rows_min100':len(ranked),
   'eligibility_extra_rows_min100':len(extras),'eligibility_extras_first_150':dict(list(extras.items())[:150]),'eligibility_complete':not extras,
   'targets':{k:{w:{'count':sum(x[2] for x in target_rows[w]),'row_loci':target_rows[w],'matching_approved_row':w in approved} for w in sorted(v)} for k,v in sorted(families.items())},
   'fanac_named_scope_token_upper':sum(r[2] for w in families['fanac'] for r in target_rows[w]),
   'fanac_named_scope_ipm_upper':upper(sum(r[2] for w in families['fanac'] for r in target_rows[w])),
   'canonical_frequency_written':False,'canonical_ranking_written':False}
out.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
