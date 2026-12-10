"""Audit conditional candidate caps without asserting membership or changing a rank."""
from pathlib import Path
import collections,decimal,hashlib,json,math,sqlite3,sys,unicodedata
D=decimal.Decimal
a,b,base,sources=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x).hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=json.loads(a.read_bytes()); W=json.loads(b.read_bytes())
assert B['raw_rows']==13183627 and B['raw_full_token_mass']==104778375
assert W['rows']==10938989 and W['total_mass']==2128165157
refs=[
 ('bnc-clean2.lemmatized_spacy_ipm6.json','2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'),
 ('sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json','4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'),
 ('hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d'),
 ('hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50')]
A=[]
for name,sha in refs:
 data=(sources/name).read_bytes();assert H(data)==sha
 A.append([(rank,w,D(str(v))) for rank,row in json.loads(data).items() for w,v in row.items()])
rows=[('expositional','adj','pon:en:latin-pivot:expositio',[0,1],('ex','positional')),
 ('projectionist','noun','jac:en:latin-pivot:projectio',[1],('pro','jectionist')),
 ('reinvention','noun','ven:en:latin-pivot:inventio',[0,1],('re','invention'))]
c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
c.execute('pragma query_only=ON')
def score(v):return min(100.,100*math.log1p(float(v))/math.log(301))
def limit(k,den,approved):return (D(k)*10**6/D(den)+sum(x[2] for x in approved)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
result={}
for w,pos,m,slots,(p,q) in rows:
 ref=w+'\t'+pos;m='stage643:model:'+m
 cid,j=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.family')=? and json_extract(payload,'$.reference')=?",('et11:family:'+m.split(':')[2],ref)).fetchone()
 z=json.loads(j);bounds=[]
 for t in ('stage643_model_rank','stage643_working_rank'):
  pp,=c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
  d=json.loads(pp);assert not d['global_certified'] and not any(x[1]==ref for x in d['recorded_competitors'])
  bounds.append(dict(projection=t,sha256=H(pp.encode()),floor=d['representative_F_lower'],status=d['status']))
 floor=min(r['floor'] for r in bounds)
 keys=[]
 for k in slots:
  s=z['slots'][k];assert ref==z['reference'] and s['status']=='undecided'
  assert c.execute('select exact_whole_slot_model from stage643_v324_effective_scope_formation where census_id=? and source_slot=?',(cid,k)).fetchone()==(None,)
  keys.append(dict(slot=k,source=s['source'],glosses=s['glosses']))
 aa=[[x for x in a0 if w in n(x[1])] for a0 in A]
 # The reconstructible source guard is deliberately larger than the approved-list envelope alone.
 bi=sum(B['wordforms'][w].values()); wi=sum(r[2] for r in W['wordforms'][w])
 split=B['split_upper'][p+' '+q];bs=sum(min(s[1:]) for s in split['cooccurrence_bins'])
 assert bs==split['overinclusive_upper_tokens']
 ws=min(W['split_constituent_counts'][p],W['split_constituent_counts'][q])
 sub=(sum(x[2] for x in aa[2])+sum(x[2] for x in aa[3]))/2
 scenarios={}
 for label,cb,cw in [('listed_token_shell',bi,wi),('include_both_possible_split_envelopes',bi+bs,wi+ws)]:
  ub=limit(cb,95796123,aa[0]);uw=limit(cw,1774340186,aa[1]);f=math.fsum([score(ub),score(uw),score(sub)])/3
  scenarios[label]=dict(BNC_count_bound=cb,UK_count_bound=cw,BNC_IPM_upper=str(ub),UK_IPM_upper=str(uw),F_upper=f,strict_conditional=f<floor)
 result[ref]=dict(census_id=cid,census_sha=H(j.encode()),source_slots=keys,only_if_assigned_to=m,
   rank_rows=bounds,approved_loci=[[[r,x,str(v)] for r,x,v in z0] for z0 in aa],
   average_subtitle_upper=str(sub),scenarios=scenarios)
assert result['projectionist\tnoun']['scenarios']['include_both_possible_split_envelopes']['strict_conditional']
assert result['reinvention\tnoun']['scenarios']['include_both_possible_split_envelopes']['strict_conditional']
assert not result['expositional\tadj']['scenarios']['include_both_possible_split_envelopes']['strict_conditional']
print(json.dumps(dict(parent='D324',rows=result,approved_source_hashes=dict(refs),bnc_receipt_sha=H(a.read_bytes()),uk_receipt_sha=H(b.read_bytes()),updated_ranks=0,canonical_ipm_written=0,
 flags=['No sense frequency inferred.','No national scope result or global roster coverage certified.','No candidate removed from required index investigation.','Subtitle bound is for printed approved spellings; no completeness claim about unrestricted variants.']),ensure_ascii=False,sort_keys=True,indent=2))
