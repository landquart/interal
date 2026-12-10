"""Read-only recorded-edge audit; exact componens and compositio never merged."""
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
from pathlib import Path
src,rr,bnc,approved=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='8e00ab1aebf634187f058afdd4c788393eff54b733abb450464cbc609ec7b686'
S='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
body=gzip.decompress(rr.read_bytes())
assert hashlib.sha256(body).hexdigest()=='9b65f80fab57f218d8f5cf80945ff0e9adb9b9c48076b9d5bab8945e003b46dc' and sha(bnc)=='30735b5043109f0f5f41b7c92a121ddde3229eb74f491037eb63b344073b83bb'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
old='stage643:model:pon:en:prefix:together:con';m='stage643:model:pon:en:latin-pivot:compositio';comp='stage643:model:pon:en:latin-pivot:componens'
FLOOR=48.851905355896314;photo='photocomposition\tnoun'
e,eh=p('stage643_owner_postroot_batch_model_split','legacy_model=?',(old,))
assert e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children'] and e['no_historical_membership_or_frequency_mutation']
assert e['exact_scope_routing']=={f'et11:membership:{k}':v for k,v in [(9133,comp),(9134,old),(9135,m),(9148,old)]}
bindings={}
for i,to in e['exact_scope_routing'].items():
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',(i,)).fetchone()
 j=json.loads(rrm);assert ml==to
 bindings[i]=dict(lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=j['word'],gloss=j['gloss'])
assert bindings['et11:membership:9133']['word']=='component' and bindings['et11:membership:9135']['word']=='composition'
raw=json.loads(body)
settings={
'biocomponent\tnoun':[(257945,1,'From bio- + component.')],
'componentise\tverb':[(1187016,1,'From component + -ise.')],
'microcomponent\tnoun':[(262415,1,'From micro- + component.')],
'tricomponent\tadj':[(258063,1,'From tri- + component.')],
'tricomponent\tnoun':[(258064,1,'From tri- + component.')],
'compony':[(415087,1,'From French componé')],
'compound':[(30961,4,'Malay kampong'),(30962,3,'from Latin componō'),(30963,8,'from Latin componō'),(30964,8,'from Latin componō')],
'compoundhood':[(721680,1,'From compound + -hood.')],
'komboni':[(1100047,1,'from English compound.')],
'photocompose\tverb':[(135249,1,'From photo- + compose.')],
photo:[(135250,1,'From photo- + composition.')]}
other={}
for ref,subset in settings.items():
 k,sep,pos=ref.partition('\t');head=[a for a in raw if a['word']==k and (not sep or a['pos']==pos)]
 assert len(head)==len(subset)
 witness=[]
 for n,count,pattern in subset:
  a,=[ar for ar in head if ar['line']==n];assert len(a['senses'])==count and pattern in a['etymology_text']
  witness.append(dict(source=S,line=n,SHA=a['sha256'],pos=a['pos'],forms=a['forms'],senses=[(i,s['id'],s['glosses']) for i,s in enumerate(a['senses'])],etymology=a['etymology_text']))
 q=c.execute('SELECT id,payload FROM '+V+" WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:pon' AND json_extract(payload,'$.reference')=?",(ref,)).fetchall()
 if q:
  (v,raw0),=q;x=json.loads(raw0);assert x['source_articles']==1 and not x['supplementary_slots']
  w,=witness;assert [s['source'] for s in x['slots']]==[[S,w['line'],i,w['SHA'],s] for i,s,g in w['senses']]
  if ref!=photo:
   assert all(s['status']=='documented_formation_admission_separate' and s['model']==(old if ref=='photocompose\tverb' else comp) for s in x['slots'])
  else:assert [s['status'] for s in x['slots']]==['prior_exact_scope_hold']
  census=dict(id=v,SHA=H(raw0),slots=x['slots'])
 else:census=None;assert not sep
 other[ref]=dict(exact_frozen_heads=witness,census=census)
decimal.getcontext().prec=55
d=decimal.Decimal;ceil=lambda x:x.quantize(d('0.000001'),rounding=decimal.ROUND_CEILING)
def cat(n):return min(d(100),d(100)*(1+n).ln()/d(301).ln())
def norm(x):return ''.join(ch for ch in unicodedata.normalize('NFKD',x.casefold()) if 'a'<=ch<='z')
z=json.loads(bnc.read_text())['photocomposition'];s=z['maximum_character_shell_only']
bcount=sum(z['spellings'].values());bextra=sum(min(a[1:]) for a in z['cooccurrence_bins'])
assert (bcount,bextra)==(8,322) and z['spellings']['photocomposition']==7
lock,_=p('ipm_source','id=?',('en/bnc-clean2.lemmatized_spacy_ipm6.json',));assert sha(approved)==lock['lock']['sha256']
dupe=sum(d(str(v)) for q in json.loads(approved.read_text()).values() for w,v in q.items() if s in norm(w))
B=ceil(d(bcount+bextra)*1000000/95796123+dupe)
projections={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 dc,=r['documented_candidates'];assert dc['F']==[FLOOR,FLOOR] and dc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:9135'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 op,oq=e['original_rank'][rank];records=json.loads(oq)['recorded_competitors']
 assert len(records)==13 and set(a[0] for a in records)=={'external'} and {a[1] for a in records if a[3]>=FLOOR}==set(other)
 sub=None;archive={}
 for tab in A:
  ar,ah=p(tab,'rank_table=? AND model=?',(rank,old));assert ar['recorded_competitors']==records;archive[tab]=ah
  if tab==A[0]:
   v,=[a for a in ar['external_blocker_source_intervals'] if a['candidate']==photo];sub=v['nonpoint_sources'];assert len(sub)==4
   assert {k.split('/')[1]:v for k,v in sub.items() if 'hermit_' in k}=={'hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':[0,.00374],'hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':[0,.002895]}
 app=d(str(sum(v[1] for k,v in sub.items() if 'hermit' in k)))/2
 limit=ceil((d(100)+cat(B)+cat(app))/3);assert limit<d(str(FLOOR))
 lp,lph=p(Q,'rank_table=? AND model=?',(rank,old));assert all(t in records for t in lp['recorded_competitors'])
 projections[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,old_rank_SHA=H(op),old_pool_SHA=H(oq),old_archive_SHAs=archive,old_active_legacy_pool_SHA=lph,exact_original_edges=records,archived_source_intervals=sub)
routes={
'compound':'Over all four frozen articles and 23 senses, all Latin-linked routes descend from the direct historical compounen, ultimately compōnō; the housing noun is a separate Malay-kampung loan. Neither comes from compositiō. AHD confirms both, including the direction of later blending.',
'compoundhood':'The frozen linguistic noun derives from compound + -hood. Exact primary Lieber 2005, Handbook of Word-Formation p377 (PDF p386) identifies compounds as the base; even alternate broader sense of compound has no compositiō donor.',
'compony':'The whole recorded heraldic adjective and supplied French/spelling variant come via heraldic componé. The frozen compōnere analysis competes with the historical Old French copon / colaphus analysis (Collins, AND); neither comes via compositiō. Do not select a canonical ancestry or register a PON membership.',
'komboni':'Single frozen EN shantytown noun is borrowed via Bantu from the homographic residential compound (not the Latin verb or compositiō), confirmed by UCT fieldwork for Bemba; Chichewa/Bemba borrowing details need not be resolved and are not changed.',
'photocompose\tverb':'V181 single exact photo- + owner retained compose verb. No route from the owner separated compositiō noun.',
'componentise\tverb':'V181 complete exact derivation via component; the frozen alternate componentize has the same documented head. Respect exact owner componens 9133.',
'typed_other_component_derivatives':'Biocomponent, microcomponent, tricomponent adj and tricomponent noun each have independent exact frozen V181 slots and literal component as parent. The two POS records remain distinct.',
photo:'Historically photo- + composition, documentary sense phototypesetting (US3041930A PDF p3). This is a true potential same-branch competitor, not eliminated by morphology. Its existing exact hold remains; only archived comparison is bounded.'}
external={
'AHD_compound':{'url':'https://ahdictionary.com/word/search.html?q=COMPOUND','local':'ahd-compound.html','SHA':'b838c119573ef911b4d101440069d160dc1b7039b3eee8f5d85c3c04e63c881b'},
'AND_componne':{'url':'https://www.anglo-norman.net/entry/componn%C3%A9','local':'and-componne.html','SHA':'d3284cc1b52d680bf5b12bd9cd13c5ffdee59b3b5cd487cf180696412ce4a278'},
'UCT_original':{'url':'https://open.uct.ac.za/server/api/core/bitstreams/d1adb2e9-bb14-46fa-ad95-2c8afa9ed308/content#page=165','local':'uct-p165.txt','SHA':'209bb7c41572948a0a28caa60cead14216ac03aee72bd7493528a7d62a5d28c0','original_PDF_SHA':'cb629674ba7350e478677ada56c242dc2718d7ce7f4b3798a10c5faa6f60536a'},
'Lieber_original':{'url':'https://coehuman.uodiyala.edu.iq/uploads/Coehuman%20library%20pdf/English%20library%D9%83%D8%AA%D8%A8%20%D8%A7%D9%84%D8%A7%D9%86%D9%83%D9%84%D9%8A%D8%B2%D9%8A/linguistics/handwordfor.pdf#page=386','page_printed':377},
'patent_original':{'url':'https://patentimages.storage.googleapis.com/d4/2b/69/d0d6e766ca9281/US3041930.pdf#page=3','patent':'US3041930A'},
'Collins_compony':{'url':'https://www.collinsdictionary.com/dictionary/english/compony'}}
for v in external.values():
 if 'local' in v:assert hashlib.sha256(gzip.decompress((rr.parent/(v['local']+'.gz')).read_bytes())).hexdigest()==v['SHA']
print(json.dumps(dict(schema='interal-d258-compositio-complete-exact-recorded-audit/1',reference_SQLite=D,model=m,legacy_model=old,projections=projections,exact_owner_event_SHA=eh,current_bindings=bindings,documented_floor=FLOOR,documented_representative='et11:lexeme:9135',frozen_evidence=other,positive_routes=routes,external_publisher_snapshots=external,photocomposition_bound={'BNC_positive_joined_counts':bcount,'BNC_positive_split_overcount':bextra,'BNC_approved_overlap':str(dupe),'BNC_IPM_upper':str(B),'web_IPM_upper':None,'subtitle_IPM_uppers':[.00374,.002895],'F_upper':str(limit)},archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
