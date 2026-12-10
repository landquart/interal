import sqlite3,json,sys,hashlib,collections,math
from pathlib import Path
C=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def up(x):return 'stage643:model:'+x
cases=[('form:de:latin-pivot:informatio','form:de:prefix:direction:in',129,4425,4,11),('ag:de:prefix:back:re:postroot:action:tion','ag:de:prefix:back:re',129,1566,2,79),('da:de:latin-pivot:traditio','da:de:prefix:across:trans',132,3417,8,5),('st:de:latin-pivot:substans','st:de:prefix:under:sub',129,11159,3,8)]
def sh(s):return hashlib.sha256(s.encode()).hexdigest()
def need(x,*d):
 if not x:raise ValueError(d)
def raw(t,w,a):
 (p,),=C.execute(f'SELECT payload FROM {t} WHERE {w}',a)
 return json.loads(p),sh(p)
def key(e):return (e[0],e[1])
def lc(d):return str(d).replace('\\t','\t')
def indexing(rows):
 q=collections.defaultdict(list)
 for e in rows:q[key(e)].append(e[-2:])
 return q
SUM=[]
for m0,p0,rev,win0,expected,nold in cases:
 m=up(m0);p=up(p0);win='et11:lexeme:'+str(win0)
 e,epin=raw('stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',(rev,p))
 need(e['authority']=='user_direct_correction' and not e['legacy_model_survives'] and e['no_historical_membership_or_frequency_mutation'] and not e['comparator_arrays_copied_to_children'] and e['archived_original_competitors_require_scope_routing'],'owner event')
 need(not C.execute('SELECT 1 FROM model WHERE id=?',(p,)).fetchall(),'stale parent remains')
 locks=e['original_admitted_binding_locks']; need(set(locks)==set(e['exact_owner_rows'])==set(e['exact_scope_routing']),'owner inventory')
 routes={}
 for scope,row in locks.items():
  rr,rp=raw('stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',(rev,scope))
  dst=e['exact_scope_routing'][scope];need(rr['exact_owner_row']==e['exact_owner_rows'][scope] and rr['exact_owner_row']['new_model']==dst,'owner row route')
  b=C.execute('SELECT m.lexeme_id,m.sense_id,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?',(scope,)).fetchone()
  need(b[:5]==(row['lexeme'],row['sense'],'de',row['word'],dst),'scope changed since owner mapping')
  routes[scope]=dict(lexeme=b[0],sense=b[1],word=b[3],model=dst,F=list(b[5:7]),typed=bool(b[7]),route_sha256=rp)
 child={s:r for s,r in routes.items() if r['model']==m};need(len(child)==expected,'exact owner route count')
 live=set(s for s, in C.execute('SELECT membership_id FROM binding WHERE model_id=?',(m,)));need(set(child)==live,'new orphan docs')
 for t in ('stage643_model_rank','stage643_working_rank'):
  a,apin=raw(t,'model=?',(m,));q,qpin=raw('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m))
  need(a['new_or_changed_model_competitor_coverage_requires_recheck'] and not a['coverage_complete'] and not a['global_certified'] and q['status']=='coverage_recheck_required' and not q['global_certified'] and not q['coverage_complete'] and not q['unbounded_or_overlapping_recorded_competitors'],'live pool state')
  need({x['lexeme'] for x in a['documented_candidates']}=={r['lexeme'] for r in child.values()},'current rep roster')
  w,=[x for x in a['documented_candidates'] if x['lexeme']==win]; floor=w['F'][0]; need(w['typed_frequency'] and floor>0 and q['documented_representative']==win and q['representative_F_lower']==floor,'typed')
  originRank,originPool=map(json.loads,e['original_rank'][t]); old=originPool['recorded_competitors'];need(len(old)==nold,'old number',m,len(old),nold)
  x=next(x for x in originRank['documented_candidates'] if x['lexeme']==win);need(x['typed_frequency'] and x['F']==w['F'] and {x['lexeme'] for x in originRank['documented_candidates']}=={r['lexeme'] for r in routes.values()},'same exact winner and old scope')
  if win0!=11159:
   need(originPool['strict_recorded_representative']==win and not originPool['global_certified'] and not originPool['unbounded_or_overlapping_recorded_competitors'],'authoritative old scoped disposition')
  def distinct(rows):return {key(x):x for x in rows if x[1] is not None}
  prior0=json.loads(e['original_model']).get('prior_frontier') or {}
  cohort_witness={}; universe_refs=[]; source_raw=None
  for at in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
   ah0,_=raw(at,'rank_table=? AND model=?',(t,p))
   arr=[(z[0][6:],z[1],z[-1]) for z in ah0['recorded_competitors'] if z[0].startswith('prior:')]
   if source_raw is None:source_raw=arr
   else:need(collections.Counter(arr)==collections.Counter(source_raw),'anonymous original raw archive drift')
  ledger=C.execute('SELECT ordinal,payload FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=? ORDER BY ordinal',(t,p)).fetchall()
  require_raw=collections.Counter(tuple(z) for z in source_raw if z[-1]==100)
  mapped_raw=collections.Counter(); mapped_final=collections.Counter()
  def recompute(IPM):
   caps={k.rsplit('/',1)[1]:v[1] for k,v in IPM.items()}
   dn=caps['deu_lemma_rank_word_ipm_corrected.json']; dx=caps['dlexdb.lemma.cleaned_ipm6.json']; he=caps['hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json']; we=caps['sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json']
   n=None if dn is None or dx is None else math.fsum([dn,dx])/2
   return math.fsum((100 if x is None else min(100,100*math.log1p(x)/math.log(301)))*(.30/math.fsum([.30]*3)) for x in (n,he,we))
  for ordinal,praw in ledger:
   x=json.loads(praw); candidates=x['origin_candidates']; before=tuple(x['prior']);after=tuple(x['reconciled'])
   need(ordinal==x['ordinal'] and x['rank_table']==t and x['model']==p and x['reason']=='compatible_origin_envelope','wrong ledger identity')
   need(before[0]==after[0] and before[1]==after[1] and before[2]==100 and candidates,'no ledger authority')
   # All compatible origins at the original score within this lane, not a name-only association.
   group=prior0[before[0]]
   def same_origin(j):
    old0=j.get('upper_F',100)
    return old0==before[-1]
   expected_slots=[(j,k) for j,k in enumerate(group) if same_origin(k)]
   need([(v['ordinal'],v['original']) for v in candidates]==expected_slots,'compatible original universe incomplete',p,ordinal,before[0],len(candidates),len(expected_slots))
   for v in candidates:
    need(v['origin_model']==p and v['original']['word']==v['word'] and len(v['evidence'])==1,'wrong prior source scope')
    src=v['evidence'][0]; need(math.isclose(recompute(src['IPM']),src['F_upper'],abs_tol=1e-10,rel_tol=0) and v['upper']==src['F_upper'],'cannot independently reproduce cap')
   need(after[-1]==max(v['upper'] for v in candidates),'not conservative envelope')
   ch=sh(json.dumps(candidates,sort_keys=True,ensure_ascii=False,separators=(',',':')))
   cohort_witness[ch]=candidates
   universe_refs.append(dict(ordinal=ordinal,raw=list(before),verified=list(after),ledger_sha256=sh(praw),compatible_origin_cohort_sha256=ch))
   mapped_raw[before]+=1; mapped_final[after]+=1
  need(mapped_raw==require_raw,'inexact anonymous original counts',p,t,mapped_raw,require_raw)
  need(mapped_final+collections.Counter(tuple(z) for z in source_raw if z[-1]!=100)==collections.Counter((z[0][6:],z[1],z[-1]) for z in old if z[0].startswith('prior:')),'bound not replayed exactly to archived owner pool')
  compact={}; oldidx=indexing(old); qidx=indexing(q['recorded_competitors'])
  for at in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
   ah,h=raw(at,'rank_table=? AND model=?',(t,p));ahidx=indexing(ah['recorded_competitors'])
   need(collections.Counter(map(key,old))==collections.Counter(map(key,ah['recorded_competitors'])),'archive coverage differs',m,at)
   # Every typed spelling preserves exactly the original four-source bound. Anonymous prior edges were lowered before the owner snapshot; bind that original owner-event raw pool, not a zip order guess.
   need(all(sorted(oldidx[k])==sorted(ahidx[k]) for k in oldidx if k[1] is not None),'named archive bound drift',m,at)
   compact[at]=h
  need(all(key(x) in oldidx and x[-2:] in oldidx[key(x)] for x in q['recorded_competitors']),'unproved child live edge')
  V=[] 
  for rid,payload in C.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.v181_whole_typed_model')=?",(m,)):
   vv=json.loads(payload); V.append([vv['reference'],rid,sh(payload),vv['source_articles']])
  need({lc(v[0]) for v in V}=={x[1] for x in q['recorded_competitors']},'V181 exact current cohort')
  mx=max([x['F'][1] for x in a['documented_candidates'] if x['lexeme']!=win]+[x[-1] for x in old]+[x[-1] for x in q['recorded_competitors']]+[r['F'][1] for r in routes.values() if r['model']!=m]+[0])
  blockers=[z for z in old if z[-1]>=floor]
  SUM.append(dict(rank_table=t,model=m,winner=win,F=w['F'],maximum_possible_F=mx,proved_exact_recorded_pool=(mx<floor),recorded_only=True,coverage_complete=False,global_certified=False,owner_history_sha256=epin,owner_revision=rev,owner_snapshot_rank_sha256=sh(e['original_rank'][t][0]),owner_snapshot_pool_sha256=sh(e['original_rank'][t][1]),old_comparison_roster=old,archive_pins=compact,routes=routes,live_rank_sha256=apin,live_q_sha256=qpin,live_edges=q['recorded_competitors'],census=V,anonymous_prior_envelope_rows=universe_refs,anonymous_prior_candidate_cohorts=cohort_witness,blockers=blockers))
print(json.dumps(SUM,ensure_ascii=False,indent=2,sort_keys=True))
