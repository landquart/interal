"""Read-only whole exact EN FORM reformatio alternatives, no scope writes."""
from pathlib import Path
import hashlib,json,sqlite3,sys
src,rr=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def j(p):return json.loads(p.read_bytes())
D='ca08ee878858165c8834b01aae8e337cf8f5ed3a6b87e4c7952ca9a6c2584553'
assert sha(rr)=='85c1afea0882ea2040b2ecc2b693a0e30bab1e2495f49172093816624f315edb'
l=j(rr);c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
old='stage643:model:form:en:prefix:back:re';m='stage643:model:form:en:latin-pivot:reformatio'
FLOOR=7.0589346877740144;HIGH=24.42988177252005
e,eh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=126',(old,))
assert e['authority']=='user_direct_correction' and not e['predecessor_owner_events'] and not e['comparator_arrays_copied_to_children'] and e['no_historical_membership_or_frequency_mutation']
assert e['exact_scope_routing']=={'et11:membership:4405':old,'et11:membership:4411':m}
own={}
for k,m0 in e['exact_scope_routing'].items():
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',(k,)).fetchone()
 assert ml==m0; d0=json.loads(rrm)
 own[k]=dict(lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=d0['word'],gloss=d0['gloss'])
assert own['et11:membership:4405']['word']=='reform' and own['et11:membership:4411']['word']=='reformation'
data={
'Reformer\tnoun':(236145,4,'From Reform (Party) + -er.','307ee7a5a21b03f0c2bec9db99e5a55de71b88fcf5cf70f2d6ef21db55587fbf',0),
'reformado':(149619,2,'From Spanish reformar, from Latin refōrmāre.',None,0),
'reformate\tnoun':(240847,1,'From reform + -ate (noun-forming suffix).','9a34517953d49a3ba9573081a1dd714653cd07b69946a17c12477c8138f284f9',0),
'reformator':(201175,1,'Partly borrowed from French réformateur and partly directly from Latin reformātor.',None,0),
'reformer\tnoun':(114816,4,'From reform + -er.','dba12a1a43cc7e30839d0a5b80ead27b1d4f831bb224ef7b79fbf7640d30fb6e',5)}
exact={}
for ref,(n,slots,edge,key,supp) in data.items():
 w,tag,pos=ref.partition('\t');head,=[a for a in l if a['word']==w and (not tag or a['pos']==pos)]
 assert head['line']==n and edge in head['etymology_text'] and len(head['senses'])==slots
 wit=None
 if key:
  v,vh=p(V,'id=?',(key,));assert v['reference']==ref and len(v['slots'])==slots and len(v['supplementary_slots'])==supp
  assert all(q['status']=='supplemental_source_only' for q in v['supplementary_slots'])
  for ix,(so,sense) in enumerate(zip(v['slots'],head['senses'])):
   assert so['source'][1:]==[n,ix,head['sha256'],sense['id']]
   if w=='reformer':assert so['model']==old and so['status']=='documented_formation_admission_separate'
   if w=='Reformer':
    if ix==0:assert so['status']=='nonindependent_or_gloss_missing' and so['alt_of']==[{'extra':'one involved in the Reformation','word':'reformer'}]
    else:assert so['status']=='documented_formation_admission_separate'
   if w=='reformate':
    assert so['status']=='prior_exact_scope_hold'
    for z in so['holds']:
     h,hh=p(z['table'],'model=? AND reference=? AND reading=?',(z['model'],ref,z['key']))
     assert hh==z['sha256'] and not h['membership_admitted']
  wit=dict(census_key=key,census_sha=vh,slots=v['slots'],supplementary=v['supplementary_slots'])
 else:
  assert not tag
 exact[ref]=dict(article_id=n,SHA=head['sha256'],pos=head['pos'],senses=[(i,x['id'],x['glosses']) for i,x in enumerate(head['senses'])],forms=head['forms'],whole_frozen_donor=edge,census=wit)
x,=[a for a in l if a['word']=='reformation' and a['line']==79049];assert 'refōrmātiō' in x['etymology_text']
ranks={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 rdc,=r['documented_candidates'];assert rdc['F']==[FLOOR,HIGH] and rdc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:4411'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 old_live,old_lh=p(Q,'rank_table=? AND model=?',(rank,old))
 a,e0=e['original_rank'][rank];r0=json.loads(e0)['recorded_competitors']
 assert r0==old_live['recorded_competitors'] and len(r0)==5 and set(x[1] for x in r0)==set(data) and all(t[3]>=FLOOR for t in r0)
 ar={}
 for tab in A:
  z,zh=p(tab,'rank_table=? AND model=?',(rank,old));ar[tab]=zh
  assert z['recorded_competitors']==r0
 ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,old_archives=ar,owner_original_SHA=[H(a),H(e0)],legacy_live_pool_SHA=old_lh,all_original_records=r0)
pub={
'Webster_English':('https://www.gutenberg.org/files/667/667-h/667-h.htm','webster-extract.txt','0ae7bb835228ae53406847993bcc68a50328cc35ca1e79a160ae42d67bb8b5c1','fdd6480a4a5071e71364e8594aff31f5463e84fe0452816060c818309dfc43a4','A monk of a reformed order.'),
'US_patent_reformate':('https://patentimages.storage.googleapis.com/a2/78/87/bb2e914fbecc44/US2918422.pdf#page=2','patent-page2.txt','e68f5b0bcfcd6d68099c7e850a21ac7072c5dafea6c3ae8e7e2cf506e4770aeb','8d266a9c800a1da8ca9946954b66dd820c606ddd5d0177edcecab71e16f6be6b','light naphtha reformate')}
po={}
for k,(url,n,h,orig,snip) in pub.items():
 path=rr.parent/n;assert sha(path)==h and snip in path.read_text()
 po[k]=dict(url=url,extract_SHA=h,publisher_file_SHA=orig)
po.update({'Academie_reformateur':dict(url='https://www.dictionnaire-academie.fr/article/A9R1228'),
'early_Spanish_Participle':dict(url='https://lalengua.es/d/autoridades/reformado'),
'Elections_Canada':dict(url='https://www.elections.ca/content.aspx?dir=his%2Fchap1&document=index&lang=e&section=res'),
'Canada_1987_platform':dict(url='https://files.poltext.org/sites/poltext.org/files/plateformesV2/Canada/CAN_PL_1989_RP_en.pdf#page=15'),
'Reform_UK_speech':dict(url='https://www.reformparty.uk/news/reform-will-stop-the-boats-in-the-first-100-days-of-government')})
route={'reformer\tnoun':'Whole four exact lower-case senses are reform+-er; participant in Reformation is semantic gloss only, engineering devices depend on relevant technical verb. Four source-edition duplicate spellings and one Russian- gloss supplementary source rows preserved; these do not add a different English donor.',
'Reformer\tnoun':'[236145,0] independence not inferred: literal case variant of lower-case historical sense; [1–3] independent political Reform-name + -er, not the ecclesiastical nominal branch.',
'reformado':'Sole English noun head and both distinct frozen readings go via Spanish reformar as participial reformado, confirmed by original Webster and historic Spanish Academy. Monk is a member of a reformed order, no derivation from noun reformatio established.',
'reformator':'Sole English agent noun head, either French réformateur or direct Latin reformator; Académie directly traces French to Latin agent reformator and the latter to the verb reformare, not action noun reformatio.',
'reformate\tnoun':'Exact product of catalytic hydrocarbon reforming, parent operative reform + -ate, separately corroborated by original refinery patent. Document contrast with inherited noun reformatio only; does not resolve prior protected authority for the technical scope and does not assign to owner 4405.'}
print(json.dumps(dict(schema='interal-d269-en-form-reformatio-positive-donor-contrasts/1',reference_SQLite=D,dictionary_extract_SHA=sha(rr),model=m,current_owner=own,original_both_projections=ranks,owner_event_SHA=eh,documented_floor=FLOOR,documented_interval=[FLOOR,HIGH],documented_incumbent='et11:lexeme:4411',exact_heads_and_protected_senses=exact,exact_separate_routes=route,publisher_evidence=po,archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
