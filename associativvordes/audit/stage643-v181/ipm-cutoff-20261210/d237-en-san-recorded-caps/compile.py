"""Combine individual SAN comparator audits without modifying either rank projection."""
from collections import defaultdict
from decimal import Decimal as D, ROUND_CEILING
import hashlib,json,math,re,sqlite3,sys,unicodedata
from pathlib import Path
ROOT,DB,BNC,DICT,UK=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_bytes())
ds=dh(DB);assert ds=='77038dbfe8164679b69bbf7652dc592cdb4c61e6313e65fef52bb251d82abe2f'
c=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
model='stage643:model:san:en:latin-pivot:sanitas';FLOOR=21.47567824213293
def ss(a): return 100 if a is None else min(100,100*math.log1p(a)/math.log(301))
def fre(source):
 p=ROOT/'interal641/repo/associativvordes/frequency lists'/source
 pin,cat=c.execute('select sha256,category from ipm_source where id=? and language=? and available=1',(source,'en')).fetchone()
 assert dh(p)==pin
 return pin,cat,{w:(int(i),ipm) for i,obj in json.loads(p.read_bytes(),parse_float=D).items() for w,ipm in obj.items()}
sources={k:fre(k) for k, in c.execute("select id from ipm_source where language='en' order by id")}
assert set(p[1] for p in sources.values())=={'normative','subtitles','web'}
def norm(s):return re.sub(r"[\s\-‐‑–—]","",unicodedata.normalize("NFC",s).casefold())
prefix={'insanity':'insanit[yi]','phytosanitary':'phytosanitar','sanitarian':'sanitarian','sanitarist':'sanitarist'}
base=js(DICT);raw=js(BNC);uk=js(UK)
ranks={};details={}; cache={}; quick=re.compile(r'insanit|sanitarian|sanitarist|phyto',re.I)
for t in ('stage643_model_rank','stage643_working_rank'):
 p,=c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()
 j=json.loads(p)
 assert not j['global_certified'] and not j['coverage_complete'] and j['status']=='coverage_recheck_required' and j['representative_F_lower']==FLOOR
 arr=j['recorded_competitors']
 assert j['unbounded_or_overlapping_recorded_competitors']==arr
 assert [z[1] for z in arr]==['insanity','insanity\tnoun','phytosanitary\tadj','sanitarian\tadj','sanitarian\tnoun','sanitarist\tnoun']
 ranks[t]={'baseline_pool_sha256':hashlib.sha256(p.encode()).hexdigest(),'status_unchanged':j['status'],'previous':arr,'proposed_comparators':[]}
 for _,ref,prev,_ in arr:
  word,_,pos=ref.partition('\t')
  if ref in details:
   ranks[t]['proposed_comparators'].append(['external',ref,prev,details[ref]['new_F_upper']]);continue
  q=[x for x in base[word] if norm(x['word'])==word and (not pos or x['pos']==pos)]
  if ref=='insanity':
   assert any(x['pos']=='noun' for x in q)
  assert q,(word,pos)
  patt=lambda s:re.search(prefix[word],norm(s))
  variants={x for y in q for x in [y['word']]+y['forms']+[z[1] for z in y['aliases']]}
  assert all(patt(x) for x in variants), (ref,variants)
  details[ref]=d={'dictionary_exact_rows':q,'frequency_envelope_pos_scope':pos or 'all','variants':sorted(variants),'old_F_upper':prev,'raw_BNC_count':sum(raw[word].values()),'raw_BNC_all_pos_wordforms':raw[word],'web_original_not_yet_admitted':True}
  cat={}
  for k,(sha,category,data) in sources.items():
   if k not in cache:cache[k]={s:q for s,q in data.items() if quick.search(norm(s))}
   hits={s:[i,str(v)] for s,(i,v) in cache[k].items() if patt(s)}
   if category=='normative':
    # Missing BNC is bounded only with captured positive occurrence of the approved head or its plural;
    # all POS counted. No positivity means keep unknown, not zero.
    positive=any(norm(w) in {word,word+'s'} for w in raw[word])
    if word=='insanity':
     # No narrowed claim: a positive raw envelope cannot supersede the existing relation with same rank math.
     u=data[word][1]
    else:
     u=None if not positive else (D(sum(raw[word].values()))*10**6/D(95796123)+sum(D(v[1]) for v in hits.values())).quantize(D('.000001'),rounding=ROUND_CEILING)
   elif category=='web':
    # Approved frozen web present for two heads; raw release denominator reconciliation is separate and never imported.
    u=sum(D(v[1]) for v in hits.values()) if data.get(word) else None
   else:
    # Existing D235 used both subtitle editions. Lift only the existing spelling cap to the full scanned envelope.
    u=sum(D(v[1]) for v in hits.values()) if data.get(word) else None
   cat[k]={'category':category,'approved_wordforms':hits,'IPM_upper':None if u is None else float(u)}
  if word=='insanity':
   d['status']='all_four_sources_already_observed_no_safe_reduction'
   d['new_F_upper']=prev
  else:
   subs=[v['IPM_upper'] for v in cat.values() if v['category']=='subtitles']
   n,=[v['IPM_upper'] for v in cat.values() if v['category']=='normative']
   w,=[v['IPM_upper'] for v in cat.values() if v['category']=='web']
   strict=(ss(n)+ss(w)+ss(sum(subs)/len(subs) if all(u is not None for u in subs) else None))/3
   d['new_F_upper']=min(prev,math.ceil(strict*10**9)/10**9)
   d['status']='strictly_dominated_for_recorded_comparison' if d['new_F_upper']<FLOOR else ('narrowed_remains_overlapping' if d['new_F_upper']<prev else 'no_strict_cap_improvement')
  d['source_caps']=cat
  ranks[t]['proposed_comparators'].append(['external',ref,prev,d['new_F_upper']])
assert details['phytosanitary\tadj']['new_F_upper']<FLOOR
assert all(v['new_F_upper']>=FLOOR for k,v in details.items() if k!='phytosanitary\tadj')
print(json.dumps({'schema':'stage643-sanitas-six-exact-rank-comparators/1','D235':ds,'model':model,'F_floor':FLOOR,
 'inputs':{k:dh(v) for k,v in {'bnc_extracted':BNC,'dictionary_extracted':DICT,'ukwac_identity_diagnostic':UK}.items()},
 'frequency_source_SHA256':{k:v[0] for k,v in sources.items()},'ukwac_authentication_diagnostic':uk,
 'exact_comparators':details,'rank_projections':ranks,'DB_writes':0,'global_certified':False,
 'coverage_closed':False,'previous_archive_rows_unchanged':True},ensure_ascii=False,indent=2,sort_keys=True))
