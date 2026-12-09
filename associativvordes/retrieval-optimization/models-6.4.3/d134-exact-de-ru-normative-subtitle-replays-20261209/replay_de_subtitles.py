"""Reproduce the historical approved German OpenSubtitles/Hermit v8 file."""
import csv,gzip,hashlib,json,re,sys,unicodedata
from collections import Counter,defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
src,lookup,expected,log,o=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={k:sha(p) for k,p in [('original',src),('lookup',lookup),('approved',expected),('historic_exclusion_ledger',log)]}
assert pins['original']=='a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc'
assert pins['lookup']=='0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884'
assert pins['approved']=='9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2'
lex=json.loads(gzip.decompress(lookup.read_bytes()));initial=Counter()
def valid(w):return len(w)<=45 and w.isalpha()
for rows,line in enumerate(src.open(encoding='utf-8',errors='ignore'),1):
 w,n=line.rstrip().rsplit(maxsplit=1);w=w.lower().strip()
 if not valid(w):continue
 q=lex.get(w) or w
 if isinstance(q,(list,tuple)):q=q[0] if q else w
 q=str(q).lower().strip()
 if not valid(q):q=w
 initial[q]+=int(n)
d=sum(initial.values())
assert (rows,len(initial),d)==(1157685,829144,155349177)
ipm=lambda n:(D(n)*D(10**6)/D(d)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
alphabet=re.compile(r'[a-zäöüß]+\Z')
removed={r['normalized_token']: D(r['ipm']) for r in csv.DictReader(log.open(),delimiter='\t')}
assert len(removed)==666
normalized=defaultdict(D)
for w,n in initial.items():
 k=''.join(unicodedata.normalize('NFKC',ch) if ('\ufb00'<=ch<='\ufb06' or '\uff01'<=ch<='\uff5e') else ch for ch in w)
 if alphabet.fullmatch(k):
  normalized[k]+=ipm(n)
assert pins['historic_exclusion_ledger']=='3cab9f1cc91727cd9f994407b542a8bcfc30a141f6a3b26152c1ae22ea3793ae'
exclude_matches=sum(normalized.get(w)==p for w,p in removed.items())
final={w:p for w,p in normalized.items() if w not in removed and not re.search(r'(.)\1{4}',w)}
assert len(final)==817871
ranked=sorted(final.items(),key=lambda z:(-z[1],z[0]))
fresh=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {p:.6f}\n  }}' for i,(w,p) in enumerate(ranked,1))+'\n}\n').encode()
assert fresh==expected.read_bytes()
out={'schema':'stage643-de-hermit-v8-fully-replayed/1','pins':pins,'raw_rows':rows,'initial_replay_denominator':d,'initial_dictionary_output_rows':len(initial),'modeled_pre_exclusion_alphabet_rows':len(normalized),'historic_exclusion_ledger_size':len(removed),'historic_exclusion_IPMs_reproduced':exclude_matches,'values_byte_identical':True,'approved_lemma_rows':len(final),'freq_total_sum':str(sum(final.values())),'canonical_frequency_changed':False,'canonical_ranking_changed':False}
o.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
