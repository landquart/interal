"""Read-only replay of broad already-authorized DE native spelling upper; no lexical allocations."""
import collections,hashlib,importlib.util,json,math,re,sqlite3,sys,unicodedata
from decimal import Decimal as D,ROUND_CEILING
from pathlib import Path
src,clean,db,module=map(Path,sys.argv[1:]);Z=importlib.util.spec_from_file_location('z',module); z=importlib.util.module_from_spec(Z);Z.loader.exec_module(z)
def filehash(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def ck(x):
 if not x:raise ValueError('input or proof guard')
WEB='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
AW='1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c'
BW='0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'
APP='3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289'
DN=1146309487; wave=re.compile(r'subst[ae]nt[ijy][vf]')
def norm(s):return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if ch.isascii() and ch.isalpha())
def keys(s):return wave.search(norm(s)) is not None
ck(filehash(src)==AW and filehash(clean)==APP)
approved=json.loads(clean.read_bytes(),parse_float=D)
ck(len(approved)==208732)
# Diagnostic every retained word, and one always-overinclusive raw pool for all three heads.
byhead={w:(r,D(v)) for r,row in approved.items() for w,v in row.items()}
expected={w:int((v*DN/1000000).quantize(D('1'))) for w,(_,v) in byhead.items()}
diagn=collections.Counter(); counts=collections.Counter(); h=hashlib.sha256();tail=b''; native=[]; n=mass=0
for chunk in z.member_bytes(src):
 h.update(chunk); lines=(tail+chunk).split(b'\n');tail=lines.pop()
 for line in lines:
  a,b=line.removesuffix(b'\r').split(b'\t',1); n+=1;q=int(a);mass+=q;w=b.decode('latin1')
  k=w.lower()
  if k in expected:counts[k]+=q
  if keys(w):native.append([n,w,q,sha(line+b'\n')])
ck(not tail and n==14793403 and mass==1627169557 and h.hexdigest()==BW)
clean_rows=[[r,w,str(v)] for w,(r,v) in byhead.items() if keys(w)]
def ipm(n):return (D(n)*1000000/D(DN)).quantize(D('.000001'),rounding=ROUND_CEILING)
raw_total=sum(o[2] for o in native);clean_total=sum((D(x[-1]) for x in clean_rows),D(0)); cap=max(ipm(max(99,raw_total)),clean_total)
massinv=sum(expected.values()); qual=[w for w in counts if counts[w]==expected[w]]
exact_approved_inverse=all((D(q)*1000000/DN).quantize(D('.000001'))==byhead[w][1] for w,q in expected.items())
C=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
lock,=C.execute('SELECT payload FROM ipm_source WHERE id=?',(WEB,)).fetchone(); ck(json.loads(lock)['lock']['sha256']==APP and json.loads(lock)['lock']['cutoffIpm'] is None)
child='stage643:model:st:de:latin-pivot:substans'; old='stage643:model:st:de:prefix:under:sub'
tg={'substantivieren','substantivierung','verbalsubstantiv'}; branch=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p0,=C.execute('SELECT payload FROM stage643_original_cap_model_disposition WHERE rank_table=? AND model=?',(t,old)).fetchone()
 b,=C.execute('SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?',(t,child)).fetchone()
 a=json.loads(p0); bb=json.loads(b);f=bb['representative_F_lower']; ck(f==51.174110833061725 and bb['status']=='coverage_recheck_required' and not bb['coverage_complete'])
 rows=[x for x in a['external_blocker_source_intervals'] if x['candidate'] in tg]; ck(set(x['candidate'] for x in rows)==tg)
 for q in rows:
  ck(q['F_upper']==66.66666666666667 and q['nonpoint_sources'][WEB]==[0,None] and q['nonpoint_sources']['de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json']==[0,0.0] and q['nonpoint_sources']['de/deu_lemma_rank_word_ipm_corrected.json']==[0,None])
  ff=math.fsum([100/3,(100*math.log1p(float(cap))/math.log(301))/3])
  branch.append(dict(rank_table=t,model=child,recorded_edge=q,conditional_F_upper=ff,strict_if_normalization_proven=ff<f,locked_roster=sha(b.encode()),legacy_roster=sha(p0.encode())))
print(json.dumps(dict(asset_sha256=AW,body_sha256=BW,approved_sha256=APP,locked_artifact_id=16010219617,native_rows_total=n,native_token_count=mass,native_rows_broad_overinclusive_for_all_three=native,matching_approved_rows=clean_rows,approved_rows=len(byhead),denominator_from_D191=DN,approved_inverse_exact_rows=exact_approved_inverse,approved_inverse_implied_mass=massinv,raw_lowercase_reconciled_count=len(qual),raw_matching_token_mass=raw_total,cleaned_matching_sum=str(clean_total),conditional_web_IPM_upper=str(cap),not_lexical_or_sense_allocation=True,source_bridge_validated_full=False,competitor_effect=branch),ensure_ascii=False,indent=2,sort_keys=True))
