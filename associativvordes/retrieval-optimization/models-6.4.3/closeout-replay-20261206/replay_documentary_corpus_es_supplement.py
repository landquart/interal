from pathlib import Path
import collections as C,gzip,hashlib,json,sys,sqlite3,csv,io,tarfile
from zipfile import ZipFile
from decimal import Decimal,ROUND_CEILING
from automatic_frequency import recalc,digest
from replay_raw_ipm_sources import broad as unicode_broad
def broad(s):return s.lower() if s.isascii() else unicode_broad(s)
O=Path(__file__).parent;R,D=map(Path,sys.argv[1:])
def load(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
p=O/'outside-source-ceiling-review.jsonl.gz'
rows=load(p)
assert len(rows)==44 and sum(r['strictly_dominated_for_documented_spelling_only'] for r in rows)==29
todo={x['key']:x for x in rows if x['language']=='es' and not x['strictly_dominated_for_documented_spelling_only']}
B={broad(w) for w in todo}
W='es/es_wordlist.lemmatized_stanza_ipm6.json';L='es/lifcach_1.1_all.lemma.cleaned_ipm6.json'
STAR=dict(autocompasión=['autocompasión','autocompasiones'],solventemente=['solventemente'],vacuo=['vacuo','vacua','vacuos','vacuas'])
A={broad(y) for x in STAR.values() for y in x}
cfg={}
with sqlite3.connect((R/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 for sid,pa in db.execute("select id,payload from ipm_source where language='es'"):cfg[sid]=json.loads(pa)['lock']
WL=O/'es_wordlist.json.tgz';WF=D/'stanza-es-contributors-full-june2026-all.jsonl.gz'; WR=json.loads((D/'stanza-es-contributors-full-june2026-all-receipt.json').read_text())
raw0=O/'Sadowsky_&_Martinez_-_LIFCACH-1.1_ALL.csv(1).zip'
assert digest(WL)=='505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d'
assert digest(raw0)=='552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2'
with tarfile.open(WL,'r:gz') as f:raw=json.load(f.extractfile('es_wordlist.json'))
assert len(raw)==2976458 and sum(raw.values())==1030901626
Wloc=C.defaultdict(list)
for k,n in raw.items():
 b=broad(k)
 if b in A:Wloc[b].append((k,n))
del raw
published=Path('interal641/repo/associativvordes/frequency lists')/W
assert digest(published)==cfg[W]['sha256']==WR['locked_approved_file_sha256']
assert WR['complete_input_replayed'] and WR['byte_identical_to_locked_approved_file']
published_rows=json.loads(published.read_text(),parse_float=Decimal)
assert len(published_rows)==64322
bylemma={w:v for r in published_rows.values() for w,v in r.items() if broad(w) in A}
assert len({w for r in published_rows.values() for w in r})==64322
Lloc=C.defaultdict(list);count=0;n=0
with ZipFile(raw0) as z:
 q,=[i for i in z.namelist() if i.endswith('.csv')]
 with z.open(q) as file:
  src=csv.reader(io.TextIOWrapper(file,encoding='cp1252',newline=''));next(src); h=next(src)
  assert (h[0],h[1],int(h[2].replace(',','')))==('_ALL_','_ALL_',451339902)
  for a,p0,c,*_ in src:
   ci=int(c.replace(',',''));count+=ci;n+=1
   b=broad(a)
   if b in B:Lloc[b].append([src.line_num,a,p0,ci])
assert n==844893 and count==451339902
UP=Decimal('0.000001')
def ceil(q,d):return (Decimal(q)*1_000_000/Decimal(d)).quantize(UP,rounding=ROUND_CEILING)
proof={}
for w,x in todo.items():
 b=broad(w); z={}; proof[w]=z
 loc=Lloc[b];rawc=sum(r[3] for r in loc)
 z[L]={'ceiling_IPM':float(ceil(rawc,451339902)),'closed_contrast':'exact original labelled lemma table, includes all observed case/accent forms and all parts of speech; exact total all raw rows equals published denominator','raw_archive_sha256':digest(raw0),'raw_line_count':n,'raw_ipm_denominator':count,'raw_bucket_loci':loc,'source_approved_sha256':cfg[L]['sha256']}
 if w in STAR:
  keys={broad(a) for a in STAR[w]}
  rawloc=[q for b in sorted(keys) for q in sorted(Wloc[b])];source_out=sorted({x for x in bylemma if broad(x) in keys})
  srccount=sum(n for _,n in rawloc)
  # Sum rather than max to allow the raw word-form and surviving Stanza transformed fields to be genuinely disjoint.
  ipm=ceil(srccount,972972054)+sum((bylemma[a] for a in source_out),Decimal(0))+Decimal('0.000010')
  z[W]={'ceiling_IPM':float(ipm),'closed_contrast':'bounded explicit Spanish inflectional sets (fixed adverb, singular/plural noun, regular gender/number adjective), all case/accent forms plus all approved Stanza output spellings in the observed candidate-form fold classes; overcount allowed','enumerated_canonical_forms':STAR[w],'raw_bucket_loci':rawloc,'raw_ipm_denominator':972972054,'replayed_lemma_keys_and_stanza_IPM':{a:str(bylemma[a]) for a in source_out},'raw_sha256':digest(WL),'full_stanza_source_replay_receipt_approved_output_sha256':WR['recomputed_approved_file_sha256'],'source_approved_sha256':cfg[W]['sha256']}
allout=[]; ctr=C.Counter()
for w,x in sorted(todo.items(),key=lambda z:(z[1]['model'],z[0])):
 z=proof[w]; out=[]
 for r in x['observations']:
  assert r['word']==w
  b={s:v.copy() for s,v in r['recomputed_source_bounds'].items()}; use={}
  for s,a in z.items():
   if b[s][1] is not None:continue
   b[s]=[0,a['ceiling_IPM']];use[s]=a
  f,cat=recalc(cfg,b);out.append(dict(word=w,POS=r['POS'],category_ceiling_evidence=use,recomputed_source_bounds=b,recomputed_categories=cat,F=f))
 after=min(x['after_upper_F'],max(u['F'][1] for u in out));ok=after<x['typed_incumbent_lower_F']
 ctr['reviewed_ES_open_headword_pairs']+=1;ctr['strict_conditional_dominations_added']+=ok;ctr['ceilings_lowered']+=after<x['after_upper_F']
 allout.append(dict(model=x['model'],language='es',key=w,before_upper_F=x['after_upper_F'],after_upper_F=after,typed_incumbent_lower_F=x['typed_incumbent_lower_F'],strictly_dominated_for_documented_spelling_only=ok,observations=out,capture_added=False,lexical_frequency_added=False,membership_added=False))
q=O/'outside-source-ceiling-es-supplement.jsonl.gz';q.write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in allout).encode(),mtime=0))
receipt=dict(counts=dict(ctr),input_index_sha256=digest(R/'index.sqlite'),source_preceding_proof_sha256=digest(p),output_sha=digest(q),claim='conditional named documentary spellings only; no new membership, capture, or positive lexical frequency; no assumption of a closed global competitor inventory')
(O/'outside-source-ceiling-es-supplement-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
print(receipt)
for x in allout:
 if x['strictly_dominated_for_documented_spelling_only']:print(x['key'],x['before_upper_F'],x['after_upper_F'],x['typed_incumbent_lower_F'])
