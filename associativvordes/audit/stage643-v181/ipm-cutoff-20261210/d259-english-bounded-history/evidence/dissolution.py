"""Audit all archival dissolution candidates and preserve their original status."""
import gzip, hashlib, json, math, sqlite3, sys, unicodedata
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
C,B,U=map(Path,sys.argv[1:]); P=Path(__file__).parent
db=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
O='stage643_owner_postroot_batch_model_split'; Q='stage643_current_recorded_pool'; V='stage643_v181_reconciled_census'
t0='stage643:model:solu:en:'; old=t0+'prefix:separation:dis'; model=t0+'latin-pivot:dissolutio'
bn='en/bnc-clean2.lemmatized_spacy_ipm6.json'; uk='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
def h(s):return hashlib.sha256(s).hexdigest()
def get(t,w,args):
 v,=db.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(v),[t,w,list(args),h(v.encode())]
def j(f):return json.loads(gzip.decompress((P/f).read_bytes()))
def n(w):return ''.join(x for x in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=x<='z')
B0,U0=B.read_bytes(),U.read_bytes()
assert h(B0)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f' and h(U0)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
for sid,p in [(bn,B0),(uk,U0)]:assert db.execute('select sha256 from ipm_source where id=?',(sid,)).fetchone()==(h(p),)
b={w:D(str(v)) for z in json.loads(B0).values() for w,v in z.items()}
u={w:D(str(v)) for z in json.loads(U0).values() for w,v in z.items()}
br=j('sol-bnc.json.gz');uw=j('sol-uk.json.gz');w=uw['targets'];lex=j('sol-lexical.json.gz')
assert (uw['raw_rows'],uw['raw_total'],uw['inferred_denominator'],uw['approved_rows'])==(10938989,2128165157,1774340186,133124)
assert all(x['archive_sha256']=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and x['lookup_sha256']=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05' for x in br.values())
owner,ol=get(O+'_history','legacy_model=? AND revision=126',(old,))
assert owner['no_historical_membership_or_frequency_mutation'] and not owner['comparator_arrays_copied_to_children']
assert owner['exact_scope_routing']=={'et11:membership:10821':old,'et11:membership:10822':model}
assert sorted(db.execute('select membership_id,model_id from binding where model_id in (?,?)',(model,old)))==[('et11:membership:10821',old),('et11:membership:10822',model)]
def census(ref):
 return get(V,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:solu' AND json_extract(payload,'$.reference')=?",(ref,))
case={}; case_locks=[]
for key in ('dissolutionism\tnoun','undissolve\tverb','dissolvable\tadj','dissolvable\tnoun','dissolver\tnoun','redissolve\tverb'):
 term,pos=key.split('\t'); native,=[z for z in lex if z['word']==term and z['pos']==pos]
 arc,jl=census(key); case_locks.append(jl);assert arc['source_articles']==1 and not arc['supplementary_slots'] and len(arc['slots'])==len(native['senses'])
 for i,(l,k) in enumerate(zip(arc['slots'],native['senses'])):
  assert l['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',native['line'],i,native['sha256'],k['id']] and l['glosses']==k['glosses']
 if term not in ('dissolutionism','undissolve'):
  assert arc['v181_whole_typed_model']==old and all(v['model']==old and v['status']=='documented_formation_admission_separate' and not v['holds'] for v in arc['slots'])
 else:
  assert arc['v181_whole_typed_model'] is None and all(x['status']=='prior_exact_scope_hold' for x in arc['slots'])
 case[key]=(native,arc,jl[-1])
nd=case['undissolve\tverb'][0]
assert [f['form'] for f in nd['forms']]==['undissolves','undissolving','undissolved','undissolved']
assert len([x for x in lex if x['word']=='undissolve'])==1 and 'From un- + dissolve.' in nd['etymology_text']
def ipm(n,den):return D(n)*1000000/den
def up(x):return x.quantize(D('.000001'),rounding=ROUND_CEILING)
def F(b,u):return float((D(100)/(3*D(301).ln())*((1+b).ln()+(1+u).ln())).quantize(D('.000001'),rounding=ROUND_CEILING))
nc={}
for term in ('dissolutionism','undissolve'):
 data=br[term];pos=sum(x[1] for x in data['spellings']); split=sum(min(x[1:]) for x in data['bins'])
 assert (pos,split)==(data['raw_shell'],data['split'])
 stem=data['normalized_cohorts'][2]; cap_b=up(ipm(pos+split,95796123)+sum(b0 for x,b0 in b.items() if stem in n(x)))
 parts={}
 if term=='dissolutionism':
  ar=w['dissolution']['raw_exact'];assert w['dissolutionist']['raw_count']==0
  raw={x[0]:x for x in ar};assert len(raw)==len(ar) and sum(x[2] for x in ar)==w['dissolution']['raw_count']==9510
  usr=sum(v for x,v in u.items() if 'dissolution' in n(x))
  cap_u=up(ipm(9510,1774340186)+usr)
 else:
  forms={'dissolve','dissolves','dissolved','dissolving'};assert set(data['normalized_cohorts'][1])==forms
  ar=w['undissolve']['raw_exact']; ev=w['exact-split-verbs']['raw_exact']
  raw={x[0]:x for x in ar+ev}; assert len(raw)==len(ar)+len(ev) and sum(x[2] for x in ar)==45
  direct=lambda r:r[1].strip().casefold().strip('".')
  de=sum(x[2] for x in ev if direct(x)=='dissolve'); assert de==18546 and ipm(de,1774340186).quantize(D('.000001'),rounding=ROUND_HALF_UP)==u['dissolve']
  assert {x for x in u if n(x) in forms}=={'dissolve','dissolved','dissolving'}
  usr=sum(v for x,v in u.items() if ('undissolv' in n(x) or n(x) in forms) and x!='dissolve')
  cap_u=up(ipm(sum(x[2] for x in raw.values()),1774340186)+usr)
  parts=dict(exact_duplicate_approved_component='dissolve',verified_same_native_tokens=de,all_exact_forms=sorted(forms))
 nc[term]=dict(BNC_IPM_upper=str(cap_b),UK_IPM_upper=str(cap_u),BNC_joined=pos,BNC_split=split,UK_combined_raw=sum(x[2] for x in raw.values()),approved_IPM_safe_extra=str(usr),F_upper=F(cap_b,cap_u),**parts)
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 li=[ol,*case_locks]
 r,rl=get(t,'model=?',(model,));q,ql=get(Q,'rank_table=? AND model=?',(t,model))
 win,=r['documented_candidates'];floor=25.962812351497046
 assert win['F']==[floor,floor] and win['typed_frequency'] and q['status']=='coverage_recheck_required' and not (q['recorded_competitors'] or r['open_internal_competitors'] or r['open_prior_competitors'] or r['open_external_competitors'])
 assert win['lexeme']==q['documented_representative']=='et11:lexeme:10822'
 baseline=json.loads(owner['original_rank'][t][1])['recorded_competitors']
 assert len(baseline)==7
 past,pl=get(Q,'rank_table=? AND model=?',(t,old)); assert past['recorded_competitors']==baseline; li.append(pl)
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  p,j=get('stage643_'+k+'_disposition','rank_table=? AND model=?',(t,old))
  assert p['recorded_competitors']==baseline;li.append(j)
  if k=='original_cap_model':oldips={e['candidate']:e['nonpoint_sources'] for e in p['external_blocker_source_intervals']}
 proof=[]
 for edge in baseline:
  assert edge[0]=='external'
  ref=edge[1]; term=ref.split('\t')[0]
  if term in nc:
   z=oldips[ref];assert z[bn]==z[uk]==[0,None] and len(z)==4 and all(v==[0,0.] for k,v in z.items() if 'hermit' in k)
   j=case[term+('\tverb' if term=='undissolve' else '\tnoun')]
   proof.append(dict(edge=edge,retained_independent_archive=True,whole_frozen_lexical_article=[j[0]['line'],j[0]['sha256']],scope_holds_preserved=True,source_points_written=False,prior_source_IPM=z,**nc[term]))
  else:
   assert ref in ('dissolvable\tadj','dissolvable\tnoun','dissolver\tnoun','redissolve\tverb')
   j=case[ref];proof.append(dict(edge=edge,positive_retained_verbal_branch=old,census_sha256=j[2]))
 maximum=max(e['F_upper'] for e in proof if 'F_upper' in e); assert maximum<floor
 rows.append(dict(rank_table=t,model=model,winner=win['lexeme'],F=win['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],live_edges=q['recorded_competitors'],archive_locks=li,recorded_only=True,coverage_complete=False,global_certified=False,maximum_possible_F=maximum,proof=dict(all_archived_edges=proof,no_IPM_or_membership_mutation=True)))
print(json.dumps(rows,ensure_ascii=False,sort_keys=True,indent=2))
