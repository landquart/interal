from pathlib import Path
import collections as C,gzip,hashlib,json,sys,sqlite3
from decimal import Decimal,ROUND_CEILING
from automatic_frequency import recalc,digest
from replay_raw_ipm_sources import broad as unicode_broad,norm
def broad(s):return s.lower() if s.isascii() else unicode_broad(s)
from reconstruct_hermit_lookup_pipeline import valid
from read_public_7z import member_bytes
from recover_public_wac_unigrams import SOURCES
O=Path(__file__).parent
R,D,S=map(Path,sys.argv[1:])
def load(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
locked=json.loads((R/'rank/receipt.json').read_text())
assert digest(R/'index.sqlite')==locked['inputs']['index']
OUT=R/'documentary-outside.jsonl.gz'
assert digest(OUT)=='48bd6bc8483c2a1fa02e82d57bce607f613579fe7762f23ed7f78d675ff215bd'
source=json.loads((S.with_name('frontier126-spelling-receipt.json')).read_text())
assert digest(S)==source['output_sha256']
A={x['model']:x for x in load(R/'rank/model-audit.jsonl.gz')}
V={(x['model'],x['word'],x['pos']):x for x in load(S)}
docs=[]; wants=C.defaultdict(set)
for x in load(OUT):
 a=A.get(x['model'])
 if not a or not (floor:=a['finite_F'][0]):continue
 opened=dict(a['outside_open'])
 for r in x['observed_outside_candidates']:
  key=r['key']
  if key not in opened:continue
  by=[V.get((x['model'],z['word'],z['pos'])) for z in r['observations']]
  if not all(by):continue
  for y in by:wants[y['language']].add(y['word'])
  docs.append((x['model'],key,floor,opened[key],by))
cfg=C.defaultdict(dict)
with sqlite3.connect((R/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 for sid,l,pa in db.execute('select id,language,payload from ipm_source'):cfg[l][sid]=json.loads(pa)['lock']
pins=json.loads((D/'subtitle-raw-surface-audit-receipt.json').read_text())['public_sources']
history={(x['language'],x['edition']):x for x in load(D/'hermit-lookup-final-filter-provenance.jsonl.gz')}
caps=C.defaultdict(dict); masses={}
UP=Decimal('0.000001')
def ceil(count,den):return float((Decimal(count)*1000000/Decimal(den)).quantize(UP,rounding=ROUND_CEILING))
for l,y in sorted(history):
 pin=pins[y+'-'+l]; src=cfg[l][pin['approved_path']]
 target={broad(w) for w in wants[l]}
 if not target:continue
 q=history[l,y]; lc=O/(l+'.lookup.gz'); srcfile=O/(y+'-'+l+'.txt')
 assert digest(lc)==q['archive_lookup_table_sha256'] and digest(srcfile)==pin['original_sha256']
 assert src['sha256']==pin['approved_sha256']
 m=json.loads(gzip.decompress(lc.read_bytes())); summary=C.Counter(); by=C.defaultdict(list); dest=C.defaultdict(set)
 for num,b in enumerate(srcfile.open('rb'),1):
  w,n0=b.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1)
  a=w.lower().strip(); r=int(n0)
  if not valid(a):continue
  v=m.get(a) or a
  if isinstance(v,(list,tuple)):v=v[0] if v else a
  k=str(v).lower().strip()
  if not valid(k):k=a
  summary[k]+=r
  b0,b1=broad(a),broad(k)
  if b0 in target:dest[b0].add(k)
  for b2 in {b0,b1}&target:by[b2].append((num,w,k,r))
 den=sum(summary.values());assert num==pin['raw_line_count'] and den==q['original_actual_denominator']
 srcdict={str(i):{w:float((Decimal(c)*1000000/Decimal(den)).quantize(UP,rounding='ROUND_HALF_UP'))} for i,(w,c) in enumerate(sorted(summary.items(),key=lambda z:(-z[1],z[0])),1)}
 digest_compiler=hashlib.sha256(json.dumps(srcdict,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
 assert digest_compiler==q['published_uncleaned_sha256'];del srcdict
 for k in summary:
  b0=broad(k)
  if b0 in target:dest[b0].add(k)
 for w in wants[l]:
  key=broad(w); keys=sorted(dest[key]); rows=by[key]
  ccount=sum(summary[k] for k in keys)
  caps[l,w][src['id']]=dict(ceiling_IPM=ceil(ccount,den),finite_raw_lemma_aggregate_only=True,transform='exact historical lowercase lemma lookup; include every matching case/accent input and every received lemma-key bucket even if routed outside broad key',normalizer=den,original_sha256=pin['original_sha256'],lookup_sha256=digest(lc),replayed_uncleaned_sha256=digest_compiler,approved_sha256=src['sha256'],coarse_normalization_key=key,complete_bucket_counts={k:summary[k] for k in keys},exact_input_or_output_matching_loci=rows)
 masses[src['id']]=dict(original_sha256=pin['original_sha256'],original_rows=num,normalizer=den,uncleaned_reproduced=digest_compiler)
 print(src['id'],'full historical published digest reproduced',flush=True)
 del m,summary
for l,f in (('it',Path('interal643-frequency-it/raw.7z')),('fr',O/'fr.7z')):
 _,pin,body,den,_,rows,total=SOURCES[l];assert digest(f)==pin
 target={broad(w) for w in wants[l]}; a=C.defaultdict(list); sha=hashlib.sha256(); rem=b''; num=0; count=0
 for chunk in member_bytes(f):
  sha.update(chunk); line=(rem+chunk).split(b'\n');rem=line.pop()
  for raw in line:
   num+=1;x,sep,w=raw.removesuffix(b'\r').partition(b'\t'); assert sep and x.isdigit()
   w=w.decode('latin1');v=int(x);count+=v
   if broad(w) in target:a[broad(w)].append((num,w,v))
 assert not rem.strip() and (num,count,sha.hexdigest())==(rows,total,body)
 sid=next(s for s in cfg[l] if s.startswith(l+'/sorted.'))
 for w in wants[l]:
  k=broad(w);cc=sum(x[2] for x in a[k]);caps[l,w][sid]=dict(ceiling_IPM=ceil(cc,den),finite_raw_lemma_aggregate_only=True,transform='full original WaC lemma census; all observed aliases sharing case/accent key; approved normalization denominator',normalizer=den,original_sha256=pin,original_body_sha256=body,approved_sha256=cfg[l][sid]['sha256'],coarse_normalization_key=k,complete_raw_bucket=a[k])
 masses[sid]=dict(original_sha256=pin,original_rows=num,normalizer=den,original_total=count,original_body_sha256=body)
rows=[]; counters=C.Counter()
for mid,key,floor,installed,by in sorted(docs,key=lambda z:(z[0],z[1])):
 new=[]
 for x in by:
  l,w=x['language'],x['word']
  z={s:v['IPM'].copy() for s,v in x['pinned_corpus_spelling_envelope_details'].items()}; use={}
  for sid,p in caps[l,w].items():
   if 'historical' in p.get('transform','') and not valid(w):continue
   prior_details=x['pinned_corpus_spelling_envelope_details'][sid]
   existing_rows=prior_details['exact_rows']+prior_details['variant_rows']
   locked_observed=float(sum((Decimal(str(t[2])) for t in existing_rows),Decimal(0)))
   hi=max(p['ceiling_IPM'],locked_observed)
   if hi<z[sid][0]:raise ValueError((l,w,sid,hi))
   if z[sid][1] is None or hi<z[sid][1]:
    use[sid]=dict(p,before_IPM=prior_details,locked_observed_numeric_floor_for_upper_bound=locked_observed,after_IPM=[0,hi]);z[sid][1]=hi
  F,cat=recalc(cfg[l],z)
  new.append(dict(word=w,POS=x['pos'],before_F=x['conditional_F_without_positive_lexical_claim'],after_F=F,recomputed_categories=cat,recomputed_source_bounds=z,category_ceiling_evidence=use))
 tight=min(installed,max(r['after_F'][1] for r in new)); strictly=tight<floor
 counters['inspected_open_headwords_with_typed_incumbent']+=1
 if tight<installed:counters['narrowed_headword_ceilings']+=1
 if strictly:counters['strict_conditional_dominations']+=1
 rows.append(dict(model=mid,language=by[0]['language'],key=key,typed_incumbent_lower_F=floor,before_upper_F=installed,after_upper_F=tight,strictly_dominated_for_documented_spelling_only=strictly,observations=new,capture_added=False,lexical_frequency_added=False,membership_added=False))
p=O/'outside-source-ceiling-review.jsonl.gz';p.write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows).encode(),mtime=0))
receipt=dict(claim='No new captures; conditional on exact observed documentary spellings and the frozen replayed normalization/lookup. Independent non-equivalent spelling, membership, sense and global horizon remain outside this proof.',counts=dict(counters),input_index_sha256=locked['inputs']['index'],source_overlay_sha256=digest(OUT),bounds_source_sha256=digest(S),source_replays=masses,output_sha256=digest(p),catalog_mutation=False)
(O/'outside-source-ceiling-review-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
print(receipt['counts'])
for r in rows:
 if r['strictly_dominated_for_documented_spelling_only']:print(r['key'],r['before_upper_F'],r['after_upper_F'],r['typed_incumbent_lower_F'])
