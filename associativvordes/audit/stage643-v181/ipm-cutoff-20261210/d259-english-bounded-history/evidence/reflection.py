"""Read-only scoped reflexio replay, conservative BNC/UK native envelopes + unknown subtitles."""
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
from pathlib import Path
src,dir_,previous,bnc_approved=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='8e00ab1aebf634187f058afdd4c788393eff54b733abb450464cbc609ec7b686'
assert sha(previous)=='b8c221a9ee350be8a7e32590dd9c06987ddad34f128925d2c7d288b0b92d080a'
files={k:dir_/f'{k}.json.gz' for k in ('bnc-pool','uk-pool','lexical-pool')}
pins={k:sha(p) for k,p in files.items()}
assert pins=={'bnc-pool': 'c4e3756c8dde97bb944c7c9c2b888e89a979d72aa6b5a9f930cc3785a3aa20c1', 'uk-pool': '6237f99417c9d7b4a99a2827bafdaeb3113aab5d094a1d9a6bd69b435573dcec', 'lexical-pool': 'f784c7bd868bd7c29a843198c6b1210868e2f7d59b085c297895bd0ebd1b0d59'}
b,u,l=[json.loads(gzip.decompress(files[k].read_bytes())) for k in ('bnc-pool','uk-pool','lexical-pool')]
assert (u['raw_total'],u['raw_rows'],u['inferred_denominator'])==(2128165157,10938989,1774340186)
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
O='stage643_owner_postroot_batch_model_split_history';V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
m='stage643:model:flex:en:latin-pivot:reflexio';old='stage643:model:flex:en:prefix:back:re';FLOOR=51.79338515417525
prev=json.loads(previous.read_text())['models'][m]
row,h=p(O,'legacy_model=? AND revision=129',(old,))
assert row['authority']=='user_direct_correction' and not row['comparator_arrays_copied_to_children'] and row['no_historical_membership_or_frequency_mutation'] and not row['predecessor_owner_events']
assert row['exact_scope_routing']==prev['owner_exact_routes']
for scope,which in row['exact_scope_routing'].items():
 z,=c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone();assert z==which
projections={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 assert h==prev['owner_originals']['129-'+rank]['owner_sha256']
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 dc,=r['documented_candidates'];assert dc['F']==[FLOOR,FLOOR] and dc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:4280'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 op,oq=row['original_rank'][rank];records=json.loads(oq)['recorded_competitors']
 assert records==prev['all_historical_edges'] and len(records)==18 and set(a[0] for a in records)=={'external'}
 archive={}
 for tab in A:
  ar,ah=p(tab,'rank_table=? AND model=?',(rank,old))
  assert ar['recorded_competitors']==records and ah==prev['projections'][rank]['archived'][tab]
  archive[tab]=ah
 projections[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,old_rank_SHA=H(op),old_pool_SHA=H(oq),old_archive_SHAs=archive,exact_original_edges=records)
def n(w):return ''.join(v for v in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=v<='z')
def forms(t):
 f={n(t),n(t.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
 try:f.add(n(t.encode('latin1').decode('utf8')))
 except UnicodeError:
  try:f.add(n(t.encode('latin1').decode('cp1252')))
  except UnicodeError:pass
 return f
decimal.getcontext().prec=55
d=decimal.Decimal
def ceil(x):return x.quantize(d('0.000001'),rounding=decimal.ROUND_CEILING)
def ipm(freq,den):return ceil(d(freq)*1000000/den)
def cat(n):return min(d(100),d(100)*(1+n).ln()/d(301).ln())
def cap(B,U):return ceil((d(100)+cat(B)+cat(U))/3)
lock,_=p('ipm_source','id=?',('en/bnc-clean2.lemmatized_spacy_ipm6.json',))
approved_sha=sha(bnc_approved);assert approved_sha==lock['lock']['sha256']
app=[(w,d(str(v))) for z in json.loads(bnc_approved.read_text()).values() for w,v in z.items()]
configs={
'metareflective': ('adj',325086,['meta'],['meta-reflective'],['metareflective\tadj']),
'pseudoreflexive':('adj',1254864,['reflexive'],['pseudo-reflexive'],['pseudoreflexive']),
'reflectron':('noun',309127,[],['reflectrons'],['reflectron\tnoun']),
'reflexmate':('noun',413683,['reflex'],['reflexmates','reflex-mate'],['reflexmate','reflexmate\tnoun'])}
out={}
for w,(pos,line,split_u,expected_forms,edges) in configs.items():
 head,=[a for a in l if a['word']==w];assert head['line']==line and head['pos']==pos
 z=b[w]; zz=u['targets'][w];s=z['maximum_character_shell_only']
 assert all(s in n(x) for x in [w]+expected_forms+[v['form'] for v in head['forms'] or []])
 aB=sum(v for lemma,v in app if s in n(lemma));assert aB==0 # no reported approved overlap, not corpus absence or zero
 Braw=sum(z['spellings'].values());assert Braw==z['raw_shell_count']
 Bsplit=sum(min(a[1:]) for a in z['cooccurrence_bins']);assert Bsplit==z['cooccurrence_upper_token_count']>0
 B=ceil(ipm(Braw+Bsplit,95796123)+aB)
 uRows={r[0]:r for r in zz['raw_exact']};uApp=dict(zz['approved_exact'])
 for q in split_u:
  op=u['targets']['split-'+q]
  for rec in op['raw_exact']:
   if q in forms(rec[1]):uRows[rec[0]]=rec
  for word,num in op['approved_exact']:
   if n(word)==q:uApp[word]=num
 Uraw=sum(r[2] for r in uRows.values());Uapproved=sum(uApp.values());assert Uraw>0
 U=ipm(Uraw+Uapproved,1774340186)
 upper=cap(B,U);assert upper<d(str(FLOOR))
 witnesses={x:prev['remaining_exact_rank_gates'][x]['witness'] for x in edges}
 out[w]=dict(full_frozen_head={'line':line,'pos':pos,'SHA':head['sha256'],'senses':[(s['id'],s['glosses']) for s in head['senses']],'etymology':head['etymology_text'],'forms':head['forms']},explicit_recorded_edges=edges,
  archive_witnesses_preserved=witnesses,orthographic_shell=s,known_checked_forms=expected_forms,bnc_joined_native_counts=Braw,bnc_positive_split_overcount=Bsplit,bnc_approved_joined_ipm=str(aB),BNC_IPM_upper=str(B),UK_joined_native_counts=zz['raw_count'],UK_conservative_exact_component=split_u,UK_joined_and_split_native_counts=Uraw,UK_duplicate_approved_tokens=Uapproved,UK_IPM_upper=str(U),F_upper_assuming_subtitles_unbounded=str(upper))
assert {r[1] for r in records if r[3]>=FLOOR}==set(prev['above_floor_different_documented_graph'])|{e for v in out.values() for e in v['explicit_recorded_edges']}
print(json.dumps(dict(schema='interal-d258-reflexio-scoped-roster-and-positive-envelope/1',reference_SQLite=D,receipt_SHAs=pins,approved_BNC_SHA=approved_sha,model=m,legacy_model=old,projections=projections,documented_floor=FLOOR,documented_representative='et11:lexeme:4280',separately_documented_routes=prev['above_floor_different_documented_graph'],numeric_bounds=out,incumbent_vs_recorded='strict',archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False,subtitles_upper_2016=None,subtitles_upper_2018=None),sort_keys=True,ensure_ascii=False,indent=2))
