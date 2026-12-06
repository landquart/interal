from pathlib import Path
import collections as C,gzip,hashlib,json,sys,sqlite3,csv
from decimal import Decimal,ROUND_CEILING
from automatic_frequency import recalc,digest,scan,observation
from replay_raw_ipm_sources import broad as raw_broad,norm
from reconstruct_hermit_lookup_pipeline import valid
from read_public_7z import member_bytes
from recover_public_wac_unigrams import SOURCES
def broad(w):return w.lower() if w.isascii() else raw_broad(w)
def load(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
O=Path(__file__).parent
B,R,D,S=map(Path,sys.argv[1:])
O129=Path('interal643-frequency-frontier129')
Lock=json.loads((R/'rank/receipt.json').read_text())
assert digest(R/'index.sqlite')==Lock['inputs']['index']
OUT=R/'extended-outside.jsonl.gz'
assert digest(OUT)==Lock['inputs']['extended_outside']
sr=json.loads(S.with_name('frontier133-four-lane-overlay-receipt.json').read_text())
assert digest(S)==sr['bounds_packet_sha256']
A={x['model']:x for x in load(R/'rank/model-audit.jsonl.gz')}
Prev={x['model']:x for x in load(B/'rank/model-audit.jsonl.gz')}
lost={m:(a['captured_finite_winner'],A[m]['admitted_finite_winner']) for m,a in Prev.items() if a['captured_finite_winner'] and m in A and not A[m]['captured_finite_winner']}
earlier={(x['model'],z['word'],z['POS']) for x in load(O129/'outside-source-ceiling-review.jsonl.gz') for z in x['observations']}
V={(x['model'],x['word'],x['pos']):x for x in load(S)}
docs=[]; wants=C.defaultdict(set); expected=set(); duplicate=0
for x in load(OUT):
 a=A[x['model']]; floor=a['finite_F'][0]
 if not floor:continue
 opened=dict(a['outside_open'])
 for r in x['observed_outside_candidates']:
  key=r['key']
  if key not in opened:continue
  spec={(x['model'],z['word'],z['pos']) for z in r['observations']}
  assert len(spec)==1
  t,=spec
  if t in earlier:duplicate+=1;continue
  assert t not in expected
  expected.add(t); z=V[t]
  assert key==z['word']+'\t'+z['pos'] and z['language']==a['language']
  wants[z['language']].add(z['word'])
  docs.append((x['model'],key,floor,opened[key],z))
assert len(expected)==len(docs)
cfg=C.defaultdict(dict)
with sqlite3.connect((R/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 for sid,l,pa in db.execute('select id,language,payload from ipm_source'):cfg[l][sid]=json.loads(pa)['lock']
pins=json.loads((D/'subtitle-raw-surface-audit-receipt.json').read_text())['public_sources']
history={(x['language'],x['edition']):x for n in ('hermit-lookup-final-filter-provenance','english-german-historical-subtitle-preimages') for x in load(D/(n+'.jsonl.gz'))}
caps=C.defaultdict(dict); masses={}
UP=Decimal('0.000001')
def ceil(count,den):return float((Decimal(count)*1000000/Decimal(den)).quantize(UP,rounding=ROUND_CEILING))
for l,y in sorted(history):
 if not wants[l]:continue
 pin=pins[y+'-'+l]; src=cfg[l][pin['approved_path']]
 target={broad(w) for w in wants[l]}
 q=history[l,y]; path=O129 if l=='fr' else O; lc=path/(l+'.lookup.gz'); srcfile=path/(y+'-'+l+'.txt')
 if not (lc.is_file() and srcfile.is_file()):continue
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
  if not valid(w):continue
  key=broad(w); keys=sorted(dest[key]); rows=by[key]
  ccount=sum(summary[k] for k in keys)
  caps[l,w][src['id']]=dict(raw_ceiling_IPM=ceil(ccount,den),finite_raw_lemma_aggregate_only=True,transform='exact historical lowercase lemma lookup; include every matching case/accent input and every received lemma-key bucket even if routed outside broad key',normalizer=den,original_sha256=pin['original_sha256'],lookup_sha256=digest(lc),replayed_uncleaned_sha256=digest_compiler,approved_sha256=src['sha256'],coarse_normalization_key=key,complete_bucket_counts={k:summary[k] for k in keys},exact_input_or_output_matching_loci=sorted(rows))
 masses[src['id']]=dict(original_sha256=pin['original_sha256'],original_rows=num,normalizer=den,uncleaned_reproduced=digest_compiler)
 print(src['id'],'exact historic digest',flush=True)
 del m,summary
if wants['fr']:
 l='fr';f=O129/'fr.7z';_,pin,body,den,_,rows,total=SOURCES[l];assert digest(f)==pin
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
  k=broad(w);cc=sum(x[2] for x in a[k]);caps[l,w][sid]=dict(raw_ceiling_IPM=ceil(cc,den),finite_raw_lemma_aggregate_only=True,transform='full original WaC lemma census; all observed aliases sharing case/accent key; approved normalization denominator',normalizer=den,original_sha256=pin,original_body_sha256=body,approved_sha256=cfg[l][sid]['sha256'],coarse_normalization_key=k,complete_raw_bucket=a[k])
 masses[sid]=dict(original_sha256=pin,original_rows=num,normalizer=den,original_total=count,original_body_sha256=body)
if wants['de']:
 l='de';SID='de/dlexdb.lemma.cleaned_ipm6.json';raw=Path('interal643-frequency-de/lem.tsv');pin='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2';assert digest(raw)==pin
 dlex=C.defaultdict(list); target={broad(w) for w in wants[l]}
 with raw.open(encoding='utf-8-sig',newline='') as f:
  s=0
  for i,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
   w=r['lem_cit'];a=int(r['lem_freq_abs']);s+=a
   k=broad(w)
   if k in target:dlex[k].append((i,w,a,r['lem_freq_nor']))
 assert i==1818746 and s==122322977
 for w in wants[l]:
  k=broad(w); v=dlex[k];cc=sum(x[2] for x in v)
  caps[l,w][SID]=dict(raw_ceiling_IPM=ceil(cc,s),finite_raw_lemma_aggregate_only=True,transform='complete mass of the official dlexDB original exact-case lem.tsv; all broad case/accent aliases summed',normalizer=s,original_sha256=pin,approved_sha256=cfg[l][SID]['sha256'],coarse_normalization_key=k,complete_raw_bucket=v)
 masses[SID]=dict(original_sha256=pin,original_rows=i-1,normalizer=s,original_total=s,raw_manifest='https://zenodo.org/records/15264903#dlex/data/lem.tsv')
approved=Path('interal641/repo/associativvordes/frequency lists')
p0={}
for l in sorted(wants):
 for s,src in cfg[l].items():
  targets={broad(w) for w in wants[l] if s in caps[l,w]}
  if not targets:continue
  obs,verified=scan(src,approved/s,targets,broad,None,None,False)
  assert verified=='verified_scan';p0[s]=obs
counter=C.Counter(); lcounter=C.Counter(); rows=[]
for mid,key,floor,installed,x in sorted(docs,key=lambda z:(z[0],z[1])):
 l,w=x['language'],x['word']; z={s:v.copy() for s,v in x['approved_source_IPM_envelopes'].items()}; use={}
 for sid,p in caps[l,w].items():
  existing=p0[sid].get(broad(w),[])
  observed=float(sum((Decimal(str(t[2])) for t in existing),Decimal(0)))
  hi=max(p['raw_ceiling_IPM'],observed)
  if hi<z[sid][0]:raise ValueError((l,w,sid,hi))
  if z[sid][1] is None or hi<z[sid][1]:
   use[sid]=dict(p,before_IPM=x['approved_source_IPM_envelopes'][sid],locked_observed_broad_spelling_rows=existing,locked_observed_numeric_floor_for_upper_bound=observed,after_IPM=[0,hi]);z[sid][1]=hi
 F,cat=recalc(cfg[l],z)
 tight=min(installed,F[1]); strict=tight<floor
 counter['inspected']+=1
 if tight<installed:counter['narrowed']+=1
 if strict: counter['strict']+=1; lcounter[l]+=1
 if mid in lost:
  counter['lost_models_prioritized']+=1
  if tight<installed:counter['lost_model_narrowed']+=1
  if strict:counter['lost_model_conditional_strict']+=1
 rows.append(dict(model=mid,language=l,key=key,word=w,POS=x['pos'],typed_incumbent_lower_F=floor,before_upper_F=installed,after_upper_F=tight,strictly_dominated_for_documented_spelling_only=strict,legacy_prior_capture_lexeme_if_lost=lost.get(mid,[None,None])[0],current_admitted_lexeme=lost.get(mid,[None,None])[1],recomputed_source_bounds=z,category_ceiling_evidence=use,recomputed_categories=cat,capture_added=False,lexical_frequency_added=False,membership_added=False))
assert len(rows)==len({(r['model'],r['word'],r['POS']) for r in rows})==len(expected)
p=O/'extended-source-ceilings.jsonl.gz';p.write_bytes(gzip.compress(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows).encode(),mtime=0))
receipt=dict(claim='No new captures; exact observed documentary spelling and frozen source normalization only.',counts=dict(counter),strict_by_language=dict(lcounter),old_rank_receipt_sha256=digest(B/'rank/receipt.json'),before_rank_receipt_sha256=digest(R/'rank/receipt.json'),old_lost_capture_models=len(lost),input_index_sha256=Lock['inputs']['index'],source_overlay_sha256=digest(OUT),bounds_source_sha256=digest(S),source_replays=masses,output_sha256=digest(p),catalog_mutation=False)
(O/'extended-source-ceilings-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
print(receipt['counts'],receipt['strict_by_language'],receipt['output_sha256'])
for r in rows:
 if r['strictly_dominated_for_documented_spelling_only'] and r['legacy_prior_capture_lexeme_if_lost']:print(r['model'],r['key'],r['before_upper_F'],r['after_upper_F'],r['typed_incumbent_lower_F'])
