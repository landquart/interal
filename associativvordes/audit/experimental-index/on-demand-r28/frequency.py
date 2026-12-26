"""Local versioned frequency attachments, never an etymological or morphological source."""
from engine import *
from decimal import Decimal
class FrequencyPack:
 """Explicitly supplied *local* source manifest. Data aren't assumed site-approved; no D423 writes."""
 def __init__(self,path):
  p=Path(path).resolve();self.m=json.loads(p.read_text());self.sources=[];self.sup=set(self.m.get('supersedes',[]))
  if self.m.get('format')!='local-scope-frequency/1' or not all(isinstance(v,str) for v in self.sup):raise ValueError('bad frequency manifest')
  ids=set();self.base=p.parent
  for item in self.m['sources']:
   s=dict(item);sid=s['id']
   if not sid or sid in ids or s['language'] not in LANG or s['type'] not in ('rank_ipm','reviewed_occurrences'):raise ValueError('invalid source')
   ids.add(sid);fp=(p.parent/s['file']).resolve()
   if not fp.is_relative_to(p.parent) or digest(fp)!=s['sha256']:raise ValueError('frequency source integrity failure')
   if s['type']=='reviewed_occurrences' and (type(s.get('N')) is not int or s['N']<=0 or not s.get('population') or not s.get('reviewer') or not s.get('denominator_receipt')):raise ValueError('reviewed same-population denominator and attribution required')
   if s['type']=='reviewed_occurrences':
    rec=s['denominator_receipt']
    if not isinstance(rec,dict):raise ValueError('denominator receipt must be a checked local file')
    rf=(p.parent/rec['file']).resolve()
    if not rf.is_relative_to(p.parent) or digest(rf)!=rec['sha256']:raise ValueError('denominator receipt hash mismatch')
    rv=json.loads(rf.read_text())
    if (rv.get('population'),rv.get('N'),rv.get('language'),rv.get('denominator_unit'))!=(s['population'],s['N'],s['language'],'word_tokens'):raise ValueError('incomparable denominator')
    s['_receipt']=rf
   s['_path']=fp;self.sources.append(s)
  self.fingerprint=sha(data(self.m).encode())
 def token(self,l,kind,corpora=None):
  from probe import check
  for s in self.sources:
   if s['language']==l and s['type']==kind:
    check(s['_path'],s['sha256'])
    if s.get('_receipt'):check(s['_receipt'],s['denominator_receipt']['sha256'])
  selected=[s for s in self.m['sources'] if s['language']==l and s['type']==kind]
  return sha(data([selected,sorted(self.sup.intersection(corpora or ())) if kind=='reviewed_occurrences' else []]).encode())
 @lru_cache(maxsize=32)
 def lookup(self,l,w):
  out=[]
  for s in self.sources:
   if s['language']!=l or s['type']!='rank_ipm':continue
   obj=json.loads(s['_path'].read_text(),parse_float=Decimal);hit=[]
   if not isinstance(obj,dict):raise ValueError('expected rank-object list')
   for objrow in obj.values():
    if not isinstance(objrow,dict) or len(objrow)!=1:raise ValueError('expected single lemma per rank')
    if w in objrow:hit.append(Decimal(str(objrow[w])))
   if len(hit)>1 or any(not x.is_finite() or x<0 for x in hit):raise ValueError('ambiguous/invalid IPM')
   out.append(dict(source=s['id'],version=s['sha256'],level='spelling_only',ipm=str(hit[0]) if hit else '0' if s.get('complete') is True else None))
  return out
 def observations(self,l,w,pos,scope):
  self.token(l,'reviewed_occurrences');out=[]
  for s in self.sources:
   if s['language']!=l or s['type']!='reviewed_occurrences':continue
   seen=set();positive=0
   with s['_path'].open(encoding='utf-8') as f:
    for line in f:
     v=json.loads(line)
     if v['population']!=s['population'] or not isinstance(v['address'],str) or not v['address'] or v['address'] in seen or type(v['affirmed']) is not bool:raise ValueError('nonunique/foreign corpus address or nonboolean judgement')
     seen.add(v['address'])
     if v['word']==w and v['pos']==pos and v['sense']==scope and v['affirmed']:positive+=1
   if len(seen)>s['N']:raise ValueError('more distinct token observations than population')
   out.append(dict(corpus=s['id'],scope=scope,positive_addresses=positive,N=s['N'],lower_ipm=str(Decimal(positive)*1000000/Decimal(s['N'])),population=s['population'],reviewer=s['reviewer'],denominator_receipt=s['denominator_receipt'],method='direct_verified_contribution_not_extrapolation',source_sha256=s['sha256']))
  return out
def primary_gate(e,z,v,pack):
 i=v['record']['id'];scope=v['scope'];thr={'N':3,'V':.5}.get(z['pos'])
 if thr is None:return dict(status='insufficient_evidence',reason='primary test applies only to N/V')
 evidence=records(e.q,'select * from sense_frequency where id=? and target_scope=?',i,scope)
 kept=[r for r in evidence if not pack or r['corpus'] not in pack.sup];extra=pack.observations(z['lang'],z['word'],z['pos'],scope) if pack else []
 passed=any(r['passes_lower']==1 and r['lower_ipm']>=thr and r['min_ipm']==thr for r in kept) or any(Decimal(r['lower_ipm'])>=Decimal(str(thr)) for r in extra)
 chain=records(e.q,'select * from scoped_primary_chain where family=? and language=? and (scope=? or candidate_id=?)',v['record']['family'],z['lang'],scope,i)
 # Do not recertify a whole national chain from a single candidate or replace a companion POS.
 return dict(status='confirmed' if passed else 'insufficient_evidence',reason='exact reading and eligible same-scope frequency reach the threshold' if passed else 'current same-scope frequency not demonstrated; spelling IPM is not sense IPM',threshold_ipm=thr,original_scope_evidence=kept,local_scope_evidence=extra,omitted_superseded=sorted(set(r['corpus'] for r in evidence)-set(r['corpus'] for r in kept)),chain_evidence_in_frozen_r28=chain,chain_scope_note='separate family-language evidence; not a new universal chain or hybrid decision',semantic_status=v['status'])
def lexical_profile(engine,l,w,pack=None):
 """Independent frequency view; NOT A or Pe. Missing IPM contributes an interval, not a point zero."""
 import math
 weights={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
 items={}
 for s in engine.d.execute('select id,category,sha256 from source30 where language=?',(l,)):
  k=engine.d.execute('select ipm,state,observed_key from lexical_ipm where lang=? and word=? and source=?',(l,w,s['id'])).fetchone()
  items[s['id']]={'category':s['category'],'revision':s['sha256'],'value':k['ipm'] if k else None,'state':k['state'] if k else 'no_index_cell','observed':k['observed_key'] if k else None}
 if pack:
  explicit={s['id']:s for s in pack.sources if s['language']==l and s['type']=='rank_ipm'}
  for v in pack.lookup(l,w):
   s=explicit[v['source']];prior=items.get(s['id']);cat=s.get('category') or (prior and prior['category'])
   if cat not in weights:return dict(status='insufficient_metadata',reason='category not supplied for added frequency source',source=s['id'],score=None)
   if prior and prior['revision']!=s['sha256'] and s.get('replace') is not True:raise ValueError('declare replace:true for a new revision of a registered rank-list ID')
   items[s['id']]={'category':cat,'revision':s['sha256'],'value':float(v['ipm']) if v['ipm'] is not None else None,'state':'local_rank_observation' if v['ipm'] is not None else 'not_observed_unknown','observed':w if v['ipm'] is not None else None}
 def score(x):return min(100,100*math.log10(1+x)/math.log10(301))
 categories={}
 for cat in weights:
  vs=[s['value'] for s in items.values() if s['category']==cat]
  if vs:
   lo=score(sum(x for x in vs if x is not None)/len(vs));hi=100 if None in vs else lo
   categories[cat]=dict(lower=lo,upper=hi,observed=sum(x is not None for x in vs),sources=len(vs))
 weight=sum(weights[k] for k in categories)
 if not weight:return dict(status='insufficient_metadata',score=None)
 lo=sum(weights[k]*v['lower'] for k,v in categories.items())/weight;hi=sum(weights[k]*v['upper'] for k,v in categories.items())/weight
 return dict(level='spelling_only_not_sense',sources=items,categories=categories,F_lower=lo,F_upper=hi,F_exact=lo if lo==hi else None,missing_policy='conservative upper bound where cutoff unavailable; never infer unobserved spelling as zero')
