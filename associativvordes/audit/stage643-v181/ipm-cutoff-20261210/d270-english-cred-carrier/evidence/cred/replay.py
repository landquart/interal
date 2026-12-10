"""Read-only, two exact CRED carrier-donor branches vs nominal Latin incredulitas."""
from pathlib import Path
import hashlib,json,sqlite3,sys
src,rr=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def j(p):return json.loads(p.read_bytes())
D='19872685f0cb142b5a3bb152d53fb58ed7769ee1cc308252d5c3c8f55223d460'
assert sha(rr)=='dc8bf0cd23285b0d5d575f3b697c7858ac5fd6d0fb7a65efb40b7fc66bd50b4e'
l=j(rr);c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
old='stage643:model:cred:en:prefix:negative:in';m='stage643:model:cred:en:latin-pivot:incredulitas'
credible='stage643:model:cred:en:latin-pivot:credibilis'
FLOOR=8.089391966368748;ev={}
for rev,raw in c.execute('SELECT revision,payload FROM stage643_owner_postroot_batch_model_split_history WHERE legacy_model=? ORDER BY revision',(old,)):
 q=json.loads(raw);assert q['authority']=='user_direct_correction' and not q['comparator_arrays_copied_to_children'] and q['no_historical_membership_or_frequency_mutation']
 for a in q['predecessor_owner_events']:assert ev[a['revision']][0]==a['event_sha256']
 ev[rev]=(H(raw),q)
assert list(ev)==[128,150]
assert ev[128][1]['exact_scope_routing']=={'et11:membership:3143':old,'et11:membership:3145':m}
assert ev[150][1]['exact_scope_routing']=={'et11:membership:3143':credible}
own={}
for i,to in [(3143,credible),(3145,m)]:
 k=f'et11:membership:{i}'
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',(k,)).fetchone()
 assert ml==to; d0=json.loads(rrm)
 own[k]=dict(lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=d0['word'],gloss=d0['gloss'])
assert own['et11:membership:3143']['word']=='incredible' and own['et11:membership:3145']['word']=='incredulity'
data={
'incredibility\tnoun':(120217,2,'From Latin incredibilitas','fdb5d865fc0f69842329f58839ce8bf0c5427dbcb7f0c822640f7510ca6d00b8'),
'incredibleness\tnoun':(120218,1,'From incredible + -ness.','1b0d9d3eb84cb2704dd95127ddaed98a8f7ac710b61b860d01303f2d96fc8e19'),
'incredibly\tadv':(120216,3,'From incredible + -ly.','867ee3122bcd18eff20e05789f7e38d7627a68e270c54481a8a8d9f677a2abde'),
'incredulosity':(1189042,1,'From incredulous + -ity on the model of formations such as curiosity.',None),
'incredulous':(39979,3,'Borrowed from Latin incrēdulus',None)}
dc={}
for ref,(n,slots,edge,key) in data.items():
 w,tag,pos=ref.partition('\t');head,=[a for a in l if a['word']==w and (not tag or a['pos']==pos)]
 assert head['line']==n and edge in head['etymology_text'] and len(head['senses'])==slots
 wit=None
 if key:
  v,vh=p(V,'id=?',(key,));assert v['reference']==ref and len(v['slots'])==slots and not v['supplementary_slots']
  for ix,(so,sense) in enumerate(zip(v['slots'],head['senses'])):
   assert so['source'][1:]==[n,ix,head['sha256'],sense['id']]
   if w!='incredibility':assert so['model']==credible and so['status']=='documented_formation_admission_separate'
   else:assert so['status']=='undecided'
  wit=dict(census_key=key,census_sha=vh,slots=v['slots'])
 else:
  assert not tag
  assert not c.execute("select id from "+V+" where json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:cred' AND json_extract(payload,'$.reference')=?",(ref,)).fetchall()
 dc[ref]=dict(article_id=n,SHA=head['sha256'],pos=head['pos'],senses=[(i,x['id'],x['glosses']) for i,x in enumerate(head['senses'])],forms=head['forms'],whole_frozen_donor=edge,census=wit)
lab=[a for a in l if a['word']=='incredulity'];assert len(lab)==1 and 'from Late Latin incredulitas' in lab[0]['etymology_text']
ranks={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 rdc,=r['documented_candidates'];assert rdc['F']==[FLOOR,FLOOR] and rdc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:3145'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 ar={};r0=None;historic={}
 for tab in A:
  z,zh=p(tab,'rank_table=? AND model=?',(rank,old));ar[tab]=zh
  if r0 is None:r0=z['recorded_competitors']
  assert z['recorded_competitors']==r0
 assert len(r0)==5 and set(x[1] for x in r0)==set(data) and all(t[3]>=FLOOR for t in r0)
 for rev,(e_sha,e) in ev.items():
  a,z=e['original_rank'][rank];assert json.loads(z)['recorded_competitors']==r0
  historic[rev]=dict(event_SHA=e_sha,archived_rank_SHA=H(a),archived_pool_SHA=H(z))
 ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,old_archives=ar,owner_originals=historic,all_original_records=r0)
pub={
'century':('https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=70',70,'e5ee634e1b6bc48686378f224f49f37914a6d488a9fa374c76971cf8f78a868d','414e2abb9dfedbbbfc01d35c1556a8206aefc7ba273d385c5d587aeeeedad7bd','incredibilita(t-)s'),
'suny':('https://dspace.sunyconnect.suny.edu/server/api/core/bitstreams/9569a99a-8944-4907-a513-4c1733b04f68/content#page=63',63,'5b04531cf646945a83a20cc4dfa867456e721590e850a4a6dc4d5013facfd495','2347ec2c9c0f180a974da9d2c7033df503e8a8e43ce91312a9b29db926f52301','his incredulosity'),
'willamette':('https://digitalcollections.willamette.edu/server/api/core/bitstreams/4ef4e12c-0be8-439e-8985-89822c3ab6cb/content#page=1',1,'b0fcc28a5650a18591fc0efd829fb5900fb59cd32dc065548664a0acbae01bae','9cddce736be8eb73e7792b08d5c56ee76411feebd8d25eeed2576b8b61611cbe','preposterous incredulosity')}
pubout={}
for k,(url,page,ph,th,phrase) in pub.items():
 x=rr.parent/(k+'-page.txt');assert sha(x)==th and phrase in x.read_text()
 pubout[k]=dict(url=url,pdf_page=page,original_pdf_SHA=ph,replayed_pdftotext_SHA=th)
pubout['Partridge']=dict(url='https://ocw.ui.ac.id/pluginfile.php/1102/mod_folder/content/0/Origins%20-%20An%20Etymological%20Dictionary%20of%20Modern%20English.pdf?forcedownload=1#page=698',pdf_page=698)
pubout['American_Heritage_Incredulous']=dict(url='https://ahdictionary.com/word/search.html?q=incredulous')
route={'incredibility\tnoun':'Both frozen noun readings have explicit Latin incredibilitas, from incredibilis, independently documented Century/Partridge. Neither descends from incredulitas; do not resolve exact POS admissions.',
'incredibleness\tnoun':'Existing exact V181 direct incredible + -ness owner 3143 branch and not inherited incredulitas.',
'incredibly\tadv':'All three frozen readings existing V181 direct incredible + -ly owner 3143 branch, no transfer across senses.',
'incredulous':'Whole archived bare head has sole English adjective article with all three readings explicitly borrowed from Latin incredulus. Source independently attests distinct adjective donor vs Latin noun incredulitas; no new model assigned.',
'incredulosity':'Whole archived bare head has sole English noun article, uncountable with no declared other spellings. Positive carrier is English incredulous + -ity (curiosity pattern preserving voiced s/z of -ous), not the inherited Old French incredulité route. Primary sources independently attest exact new noun usage, not etymology by themselves. No inference of registered new membership or of zero frequency.'}
print(json.dumps(dict(schema='interal-d268-cred-incredulitas-positive-donor-contrasts/1',reference_SQLite=D,dictionary_extract_SHA=sha(rr),model=m,current_owner=own,original_both_projections=ranks,documented_floor=FLOOR,documented_incumbent='et11:lexeme:3145',exact_heads_and_protected_senses=dc,exact_separate_routes=route,publisher_evidence=pubout,archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
