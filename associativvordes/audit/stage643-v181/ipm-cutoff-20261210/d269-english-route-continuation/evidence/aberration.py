"""Read-only English aberratio exact archival and frequency-envelope replay."""
from pathlib import Path
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
src,path,pooled,approved=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def abc(p):return gzip.decompress(p.with_name(p.name+'.gz').read_bytes())
def j(p):return json.loads(p.read_bytes() if p.exists() else abc(p))
D='b6d81c47a75c1b0bb3d824270856883fcc311d8fbf319b3a32429b95a5d76d8a'
paths={'bnc-exact':path/'bnc-exact.json','uk-pool':pooled/'uk-pool.json','lexical-pool':pooled/'lexical-pool.json'}
pins={k:hashlib.sha256(abc(x)).hexdigest() for k,x in paths.items()}
assert pins=={'bnc-exact': 'c6ae0e4558ac3bba0fbcaef22bd0a4113fabe354cc26204aa4837ddfc9adb8cc', 'uk-pool': '280560e04fef7b1dc03d4fad29900074282b2d525146e3b563008e4b27488f3b', 'lexical-pool': 'db198807de88841d3bd91e61aee3cdb79e507fee259d55cd56f762978a9135e0'}
b,u,l=[j(x) for x in paths.values()]
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
old='stage643:model:err:en:prefix:away:ab';m='stage643:model:err:en:latin-pivot:aberratio';FLOOR=15.056423301353433
ev,eh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=126',(old,))
assert ev['authority']=='user_direct_correction' and not ev['predecessor_owner_events'] and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
assert ev['exact_scope_routing']=={'et11:membership:3935':m,'et11:membership:3938':old}
own={}
for k,m0 in ev['exact_scope_routing'].items():
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b on m.id=b.membership_id where m.id=?',(k,)).fetchone()
 assert ml==m0; d0=json.loads(rrm)
 own[k]=dict(lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=d0['word'],gloss=d0['gloss'])
assert own['et11:membership:3938']['word']=='aberrant' and own['et11:membership:3935']['word']=='aberration'
settings={
'aberrational\tadj':(370,'8adeca2037fc28f90945ccd26ba9af9e0b49eb4710a55c55e93fca658f2b0fbb','From aberration + -al.','undecided'),
'microaberration\tnoun':(978574,'9a7d26bd6f9984e080c276c6d2b49c7ff28ee10072a634515db087e955864470','From micro- + aberration.','prior_exact_scope_hold')}
dc={}
for ref,(n,k,edge,status) in settings.items():
 w,pos=ref.split('\t');head,=[a for a in l if a['word']==w and a['pos']==pos]
 assert head['line']==n and edge in head['etymology_text']
 v,vh=p(V,'id=?',(k,));assert v['reference']==ref and len(v['slots'])==len(head['senses'])==1 and not v['supplementary_slots']
 so=v['slots'][0];sense=head['senses'][0]
 assert so['source'][1:]==[n,0,head['sha256'],sense['id']] and so['status']==status
 for xx in so['holds']:
  hs,hh=p(xx['table'],'model=? AND reference=? AND reading=?',(xx['model'],ref,xx['key']))
  assert hh==xx['sha256'] and not hs['membership_admitted']
 dc[ref]=dict(article_id=n,SHA=head['sha256'],sense=(sense['id'],sense['glosses']),forms=head['forms'],census=k,census_SHA=vh,prior_status=status,hold_evidence=so['holds'],direct_formation=edge)
adv,advh=p(V,'id=?',('8f28dfb4d981bc4554625e17545ca39f9e29f5e69ae1b10a13b8100bb9f5c601',))
assert adv['reference']=='aberrantly\tadv' and adv['whole_typed_model']==old and not adv['supplementary_slots']
q,=adv['slots'];assert q['source'][1:3]==[75429,0] and q['status']=='documented_formation_admission_separate'
route,=q['proofs'];source,=route['anchors']
assert source['scope']=='et11:membership:3938' and source['model']==old
prior=route['prior'];row,hh=p(prior['table'],'model=? AND reference=? AND sense=?',(old,adv['reference'],prior['key']));assert hh==prior['sha256']
assert 'aberrant' in ' '.join(q['glosses'])
decimal.getcontext().prec=55
d=decimal.Decimal;ceil=lambda x:x.quantize(d('0.000001'),rounding=decimal.ROUND_CEILING)
def cat(n):return min(d(100),d(100)*(1+n).ln()/d(301).ln())
def norm(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
def forms(t):
 f={norm(t),norm(t.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
 try:f.add(norm(t.encode('latin1').decode('utf8')))
 except UnicodeError:
  try:f.add(norm(t.encode('latin1').decode('cp1252')))
  except UnicodeError:pass
 return f
appsrc,_=p('ipm_source','id=?',('en/bnc-clean2.lemmatized_spacy_ipm6.json',));assert sha(approved)==appsrc['lock']['sha256']
app=[(w,d(str(v))) for z in j(approved).values() for w,v in z.items()]
uk=u['targets'];assert (u['raw_total'],u['raw_rows'],u['inferred_denominator'])==(2128165157,10938989,1774340186)
bounds={}
for ref in settings:
 w,pos=ref.split('\t');shell=w if w=='aberrational' else 'microaberrat'
 bimp=b['splits'][w];co=bimp['count'];assert co==sum(min(q[1:]) for q in bimp['bin_rows'])=={'aberrational':51,'microaberration':29}[w]
 raw=sum(b['raw_rows'][shell].values());assert raw=={'aberrational':1,'microaberration':0}[w];assert raw+co>0
 ad=sum(v for key,v in app if shell in norm(key))
 B=ceil(d(raw+co)*1000000/95796123+ad)
 forms_={'aberration'} if w=='aberrational' else {'aberration','aberrations'}
 # The d258 list uses a deliberately broad aberration archive mask for
 # aberrational; preserve every potential joined lexical token, including suffixes.
 ur={r[0]:r for r in uk[w]['raw_exact'] if any(shell in q for q in forms(r[1]))}
 ura=dict((key,v) for key,v in uk[w]['approved_exact'] if shell in norm(key))
 for rr in uk['split-aberration']['raw_exact']:
  if forms(rr[1])&forms_:ur[rr[0]]=rr
 exact0=sum(rr[2] for rr in ur.values() if rr[1].strip().casefold().strip("'\".")=='aberration')
 fixed,=[v for key,v in uk['split-aberration']['approved_exact'] if key=='aberration']
 assert exact0==fixed==2851
 # Strictly include the independently proved display overlap only once;
 # retain any other affected approved rows as additional upper mass.
 ura.update((k,v) for k,v in uk['split-aberration']['approved_exact'] if norm(k) in forms_ and k!='aberration')
 ct=sum(rr[2] for rr in ur.values());assert ct>0
 U=ceil(d(ct+sum(ura.values()))*1000000/1774340186)
 Udouble=ceil(d(ct+sum(ura.values())+fixed)*1000000/1774340186)
 bounds[ref]=dict(BNC_IPM_upper=str(B),BNC_split_overcount=co,BNC_exact_shell_positive_native_rows=b['raw_rows'][shell],UK_IPM_upper=str(U),UK_if_also_double_padded=str(Udouble),UK_fixed_D256_aberration_preimage=exact0,UK_native_count=ct,UK_other_padded_approved_count=sum(ura.values()))
ranks={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 rdc,=r['documented_candidates'];assert rdc['F']==[FLOOR,FLOOR] and rdc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:3935'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 old_live,old_lh=p(Q,'rank_table=? AND model=?',(rank,old))
 a,e=ev['original_rank'][rank];r0=json.loads(e)['recorded_competitors']
 assert r0==old_live['recorded_competitors'] and len(r0)==3 and set(x[1] for x in r0)==set(settings)|{adv['reference']}
 ar={};hist={}
 for tab in A:
  z,zh=p(tab,'rank_table=? AND model=?',(rank,old));ar[tab]=zh
  assert z['recorded_competitors']==r0
  if tab==A[0]:hist={v['candidate']:v['nonpoint_sources'] for v in z['external_blocker_source_intervals']}
 bound={}
 for ref,nx in bounds.items():
  subt={k:x for k,x in hist[ref].items() if 'hermit_' in k}
  S=sum(d(str(x[1])) for x in subt.values())/2;assert len(subt)==2
  F=ceil((cat(d(nx['BNC_IPM_upper']))+cat(S)+cat(d(nx['UK_IPM_upper'])))/3)
  Fdouble=ceil((cat(d(nx['BNC_IPM_upper']))+cat(S)+cat(d(nx['UK_if_also_double_padded'])))/3)
  assert max(F,Fdouble)<d(str(FLOOR))
  bound[ref]=dict(**nx,F_upper=str(F),F_upper_even_if_UK_double_padded=str(Fdouble),archived_subtitle_intervals=subt)
 ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,archived_owner_rank_SHA=H(a),archived_owner_pool_SHA=H(e),old_archives=ar,live_legacy_pool_SHA=old_lh,all_original_records=r0,bounds=bound)
print(json.dumps(dict(schema='interal-d267-err-aberratio-exact-recorded-proof/1',reference_SQLite=D,receipt_SHAs=pins,model=m,current_owner=own,original_both_projections=ranks,owner_event_SHA=eh,documented_floor=FLOOR,documented_incumbent='et11:lexeme:3935',exact_heads_and_protected_senses=dc,exact_other_branch={'aberrantly\tadv':{'census_sha':advh,'formation':'aberrant+-ly; exact adjective owner 3938, not the -atio nominal branch','source':q['source'],'prior_proof_sha':hh}},
 archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
