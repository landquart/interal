"""Both exact D269 English owner-child recorded competitions; read-only."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,BA,B0=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:Bh,W:Wh}
b,w=J(Bp),J(Wp)
assert b['rows']==13183627 and w['rows']==10938989 and w['mass']==2128165157
ba=[(key,x) for row in J(BA).values() for key,x in row.items()]
cache=J(B0)['prevalency'];assert cache=={'direct':{},'grouped_extra_upper':0,'length_overlap':[],'part_totals':[0]}
opts=[('val','prefix:before:prae','french-pivot:prevalence',130,12351,'prevail',12352,'prevalence',13.330599627762934,
 {'prevalency':(['prevalency','prevalencies','prevalencie'],424619,1,'Either from prevalent + -ency or Latin praevalentia.')}),
 ('ordin','prefix:under:sub','latin-pivot:subordinatio',165,8485,'subordinate',8490,'subordination',11.237381801887969,
 {'subordinately\tadv':(['subordinately'],231247,1,'From subordinate + -ly.'),
  'subordinator\tnoun':(['subordinator','subordinators'],166669,2,'From subordinate + -or.')})]
O='stage643_owner_postroot_batch_model_split'
ids=lambda n:f'et11:membership:{n}';lex={x['line']:x for x in J(L)}; rows=[]
for fam,oldmodel,newmodel,rev,pid,pword,cid,cword,floor,scope in opts:
 main=f'stage643:model:{fam}:en:{oldmodel}';target=f'stage643:model:{fam}:en:{newmodel}'
 ev,eh=get(O+'_history','legacy_model=? AND revision=?',(main,rev))
 assert c.execute(f'select revision from {O}_history where legacy_model=?',(main,)).fetchall()==[(rev,)]
 assert ev['authority']=='user_direct_correction' and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
 assert not ev['predecessor_owner_events'] and ev['exact_scope_routing']=={ids(pid):main,ids(cid):target}
 for n,word,model in [(pid,pword,main),(cid,cword,target)]:
  rr,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where m.id=?',(ids(n),))
  assert rr==(ids(n),f'et11:lexeme:{n}',f'et11:sense:{n}',model,word)
 proof={}
 for ref,(forms,idx,senses,literal) in scope.items():
  v=lex[idx];assert v['word']==ref.split('\t')[0] and len(v['senses'])==senses and v['etymology_text'].endswith(literal)
  if fam=='val':
   z,=v['senses']; assert z['glosses']==['prevalence'] and v['pos']=='noun'
   assert not c.execute("select 1 from stage643_v181_reconciled_census where json_extract(payload,'$.language')='en' and json_extract(payload,'$.family')='et11:family:val' and json_extract(payload,'$.reference') in ('prevalency','prevalency\tnoun')").fetchone()
   loc,lh=get('stage643_v43_optional_bare_or_historical_source_loci','model=? AND original_reference=?',(main,ref)); vv=loc['source_details']
   assert loc['original_reference_POS'] is None and not loc['membership_admitted'] and vv['literal_formation']==literal and vv['legacy_untyped_origin']['mode']=='single_pinned_reading_search_hint_only'
   pv=dict(bare_optional_only=True,prior_locus_sha256=lh,frozen_slot=z)
  else:
   ce,ch=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:ordin' AND json_extract(payload,'$.reference')=?",(ref,))
   assert ce['source_articles']==1 and not ce['supplementary_slots'] and len(ce['slots'])==senses and ce['v181_whole_typed_model'] is None
   held=[]
   for ix,(so,nn) in enumerate(zip(ce['slots'],v['senses'])):
    assert so['status']=='prior_exact_scope_hold' and so['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',idx,ix,v['sha_without_newline'],nn['id']] and so['glosses']==nn['glosses']
    h,=so['holds'];assert h['model']==main
    hz,hzh=get(h['table'],'model=? AND reference=? AND reading=?',(main,ref,h['key']));assert hzh==h['sha256']
    assert hz['classification']=='hold:separate_exact_contrast' and not hz['membership_admitted']
    held.append(dict(source=so['source'],glosses=so['glosses'],holds_sha=hzh))
   pv=dict(census_sha256=ch,all_held_senses=held,terminal_uncertain_and_preserved=True)
  rawB={};rawW={};apW={};bn=wn=0; cuts={}
  for f in forms:
   i,j=b['targets'][f],w['targets'][f]
   assert [z[:2] for z in i['joins']]==[z[:2] for z in j['joins']]==[[f[:k],f[k:]] for k in range(1,len(f))]
   for _,_,u,zz in i['joins']:assert u==sum(min(x,y) for _,x,y in zz)
   for a,v in i['joined'].items():assert a not in rawB or rawB[a]==v;rawB[a]=v
   for zz in j['joined_raw']:assert zz[0] not in rawW or rawW[zz[0]]==zz;rawW[zz[0]]=zz
   for zz in j['joined_approved']:assert zz[0] not in apW or apW[zz[0]]==zz;apW[zz[0]]=zz
   lo=sum(z[2] for z in i['joins']);hi=sum(min(g+e,k+f0) for _,_,g,k,e,f0 in j['joins']);cuts[f]=[lo,hi];bn+=lo;wn+=hi
  bn+=sum(rawB.values());wn+=sum(z[2] for z in rawW.values())+sum(z[2] for z in apW.values())
  oldBa=[(k,v) for k,v in ba if any(f in norm(k) for f in forms)]
  bc=up(bn,95796123)+sum(x[1] for x in oldBa);wc=up(wn,1774340186)
  assert bc>0 and wc>0 and any(norm(z[1]) in set(forms) for z in rawW.values())
  f=(math.log1p(bc)+math.log1p(wc))*100/(3*math.log(301));assert f<floor
  proof[ref]=dict(all_aliases_charged=forms,physical_bound_counts={B:bn,W:wn},native_bounds={B:[0,bc],W:[0,wc]},all_cuts=cuts,F_max=f,native_head_pin=[idx,lex[idx]['sha_without_newline']],
   approved_bnc_padding=oldBa,matched_uk_raw_rows=list(rawW.values()),historical_subtitle_point_not_claimed=True,**pv)
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,main));r,rh=get(t,'model=?',(main,))
  old=p['recorded_competitors'];assert [z[1] for z in old]==list(scope) and all(z[0]=='external' for z in old)
  kr,kp=map(json.loads,ev['original_rank'][t]);assert kp['recorded_competitors']==old and {x['lexeme'] for x in kr['documented_candidates']}=={f'et11:lexeme:{pid}',f'et11:lexeme:{cid}'}
  old_archive=old+([['internal','et11:membership:12356',36.18977983339075,36.18977983339075]] if fam=='val' else [])
  archive={};facts0={}
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   tab='stage643_'+k+'_disposition'; ar,arh=get(tab,'rank_table=? AND model=?',(t,main));assert ar['recorded_competitors']==old_archive;archive[tab]=arh
   if k=='original_cap_model':se={x['candidate']:x['nonpoint_sources'] for x in ar['external_blocker_source_intervals']}
  if fam=='val':
   guard,gh=get('stage643_v24_explicit_historical_wrong_model_guards','rank_table=? AND model=?',(t,main));assert guard['exact_removed_edges']==old_archive[-1:]
   q=guard['proofs'][0];assert q['scope']=='et11:membership:12356' and q['word']=='valuation' and q['archive_sense']['gloss']=="An estimation of something's worth." and q['other_historical_alternatives_preserved']==['stage643:model:val:en:french-pivot:value-nominalization','counterfactual:en:val:french-pivot:valuer']
   assert not c.execute('SELECT * FROM membership WHERE id=?',(q['scope'],)).fetchall()
   facts0=dict(retained_archive_edge=old_archive[-1],V24_existing_exact_authority_sha=gh,documented_same_parent_v24=q,no_valuation_lexical_removal_or_new_route=True)
  for ref in scope:
   d=se[ref];assert d[B]==d[W]==[0,None] and all(x==[0,0.] for k,x in d.items() if 'hermit_' in k)
  assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(t,main)).fetchall()
  q,qh=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,target)); rr,rrh=get(t,'model=?',(target,)); rep,=rr['documented_candidates']
  assert rep['lexeme']==q['documented_representative']==f'et11:lexeme:{cid}' and q['representative_F_lower']==floor==rep['F'][0] and rep['typed_frequency']
  assert q['status']=='coverage_recheck_required' and not q['recorded_competitors'] and not q['coverage_complete'] and not q['global_certified'] and not rr['open_internal_competitors'] and not rr['open_prior_competitors'] and rr['new_or_changed_model_competitor_coverage_requires_recheck']
  rows.append(dict(model=target,rank_table=t,winner=rep['lexeme'],F=rep['F'],F_lower=floor,live_q_sha256=qh,live_rank_sha256=rrh,
   predecessor_q_sha256=ph,predecessor_rank_sha256=rh,owner_event_sha256=eh,archived=archive,archived_full_comparator_roster=old_archive,previous_exact_live_edges=old,
   source_proofs={ref:dict(edge=x,archived_source_caps=se[ref],**proof[ref]) for x in old for ref in (x[1],)},maximum_possible_F=max(x['F_max'] for x in proof.values()),valuation_already_documented_wrong_route=facts0,
   recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=rows,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BA,B0)},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
