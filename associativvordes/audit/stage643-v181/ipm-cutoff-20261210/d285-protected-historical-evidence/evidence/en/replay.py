"""Read-only V53 same-carrier supplemental proof after intervening exact owner partitions."""
from pathlib import Path
import hashlib,json,sqlite3,sys
D=Path(sys.argv[1]);P=Path(__file__).parent
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
pin='45c26961e37ba0a2232f918e2571dd8ba1b8739b099c2e56c56978d4a97a258d'
pin=sha(D)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone();return json.loads(x),H(x)
base='stage643:model:'
t0=base+'tribu:en:prefix:direction:ad';s0=base+'son:en:prefix:together:con'
nom=base+'tribu:en:latin-pivot:attributum';act=base+'tribu:en:latin-pivot:attributio';ive=base+'tribu:en:native-suffix:adjectival:-ive'
son=base+'son:en:latin-pivot:consonans';dias=base+'son:en:latin-pivot:dissonans'
owner='stage643_owner_postroot_batch_model_split_history';slots='stage643_owner_postroot_batch_scope_route_history';V='stage643_v53_exact_grammar_and_technical_national_cohorts';C='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
O={};Oraw={}
for old,revs,ps in [(t0,(127,159),('67bd02b38d9db1d3a431c80010cd27511ad8786afafe115357218e21d5300c51','2cd433186e2ef8ce176acb285966ac37f8344ff3361e6f12b3ae1fd59cba8239')),(s0,(127,131),('fb735f07390359fb2633206bf06f47e47c79137a51bbd8da09a96f33f0982bbe','05018af950d7975d0731c5e55b0943b15559616e03b1d60c6855479e0fb689f2'))]:
 assert [x[0] for x in c.execute('SELECT revision FROM '+owner+' WHERE legacy_model=? ORDER BY revision',(old,))]==list(revs)
 assert not c.execute('SELECT 1 FROM model WHERE id=?',(old,)).fetchone() and not c.execute('SELECT 1 FROM binding WHERE model_id=?',(old,)).fetchone()
 O[old]={};Oraw[old]={}
 for i,(r,h0) in enumerate(zip(revs,ps)):
  e,h=p(owner,'legacy_model=? AND revision=?',(old,r));assert h==h0 and e['authority']=='user_direct_correction' and e['no_historical_membership_or_frequency_mutation'] and not e['comparator_arrays_copied_to_children']
  assert e['legacy_model_survives']==(i==0)
  first=[] if i==0 else [dict(event_sha256=ps[0],packet_sha256=Oraw[old][revs[0]]['packet_sha256'],revision=revs[0],survives=True)]
  assert e['predecessor_owner_events']==first
  Oraw[old][r]=e
  O[old][r]=dict(event_SHA=h,exact_scope_routing=e['exact_scope_routing'],archive_rank_pool_SHA={t:[H(x) for x in e['original_rank'][t]] for t in R})
model_keys={}
for id0,w,g,dest,rv,sup in [(12231,'attribute','A characteristic or quality of a thing.',nom,159,t0),(12232,'attribution','The act of attributing something.',act,127,t0),(12242,'attributive','Attributing; characterized by attributing; effecting attribution.',ive,159,t0),(10892,'consonant','согласный звук',son,127,s0),(10893,'consonance','созвучие, звуковое согласие',son,131,s0),(10900,'consonantal','согласный, относящийся к согласным',son,127,s0)]:
 k=f'et11:membership:{id0}'; lx=f'et11:lexeme:{id0}'; se=f'et11:sense:{id0}'
 m,h=p('membership','id=?',(k,));ev,eh=p(slots,'scope=? AND revision=?',(k,rv))
 n,nh=p('model','id=?',(dest,));assert n['historical_superseded_model']==sup
 assert ev['exact_owner_row']==Oraw[sup][rv]['exact_owner_rows'][k] and Oraw[sup][rv]['exact_scope_routing'][k]==dest
 assert (m['word'],m['gloss'],m['scope'],m['sense'],m['lexeme'],m['documented_model'])==(w,g,k,se,lx,dest)
 actual,=c.execute('SELECT b.model_id,m.sense_id,m.lexeme_id,l.word FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?',(k,));assert actual==(dest,se,lx,w)
 model_keys[k]=dict(word=w,gloss=g,scope=k,sense=se,registry_model=dest,national_model_SHA=nh,membership_SHA=h,scope_owner_SHA=eh,owner_revision=rv,owner_proof_SHA=ev['exact_owner_row']['proof_sha256'])
assert [x[0] for x in c.execute("SELECT id FROM model WHERE family='et11:family:tribu' AND language='en' AND (id LIKE '%attribut%' OR id LIKE '%con' OR id LIKE '%ad' OR id LIKE '%-ive') ORDER BY id")]==[act,nom,ive,base+'tribu:en:prefix:together:con']
assert c.execute("SELECT count(*) FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.family='et11:family:tribu' AND m.language='en' AND l.word='attribute'").fetchone()==(1,)
assert not c.execute("SELECT 1 FROM model WHERE family='et11:family:son' AND language='en' AND id LIKE '%inconson%'").fetchone()
nll=P/'native.json';assert sha(nll)=='d16025faf2fee9485a443aea2484f3a82b11ede995b2c5612887bb660f137806';src={x['line']:x for x in json.loads(nll.read_bytes())}
NL='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
sons={}
for line,po,gs in [(3604,'noun','A sound that'),(3605,'adj','Consistent, harmonious'),(214252,'noun','Harmony; agreement')]:
 d=src[line];assert d['pos']==po and any(gs in x['glosses'][0] for x in d['senses'])
 terms=('consonant','cōnsonāns') if line<4000 else ('consonance','cōnsonantia');assert d['word']==terms[0] and terms[1] in d['etymology_text']
 sons[line]=d
assert next(x['etymology_text'] for x in src.values() if x['line']==13653)=='Borrowed from Latin attributus.'
assert next(x['senses'][0]['glosses'][0] for x in src.values() if x['line']==13652)=='A characteristic or quality of a thing.'
well='bf08f2bffa36a12487c3aae1112a6a4d4d126a3743c201cbc09eac1c8d8caac6'
assert sha(P/'consonantly.html')==well and '1532' in (P/'consonantly.html').read_text()
RANK={}
for model in (son,dias,act,nom,ive):
 RANK[model]={}
 for lane in R:
  z,h=p('stage643_current_recorded_pool','rank_table=? AND model=?',(lane,model));RANK[model][lane]=dict(current_pool_SHA=h,comparison_refs=[r[1] for r in z['recorded_competitors']])
cases=[
 (s0,'consonantly\tadv','9c9aa3ca739791c519f8938827662d58989213a2f16ecce310a120bfcc0533a0',178898,0,'From consonant + -ly.',son),
 (s0,'inconsonant\tadj','8b53d7dc6ff89d57329dd82bbe43ca36660cc005d7b71ba139e5c301601621d1',303294,0,'From in- + consonant.',son),
 (t0,'attributer\tnoun','231a746b526ee60f682ab99a2a0500a50f70e85befc73b625094eb30f52703aa',675502,0,'From attribute + -er.',None),
 (t0,'attributable\tadj','389375364a6bc933558eb4f8b3113b7b071f4d80db6695741ddc40a2649aa178',133176,0,'From attribute + -able.',None),
 (t0,'misattribute\tverb','b54d7848542b4905e7ead21b75e72c34dfc0b2067c016e5519a38d5483c2fc57',259445,0,'From mis- + attribute.',None)]
out=[];blocked=[]
for old,ref,cid,il,sl,et,active in cases:
 ar=src[il];rec,ceh=p(C,'id=?',(cid,));alt,alh=p('stage643_v158_alternate_source_census','id=?',(rec['v158_alternate_source_census_key'],));so=rec['slots'][sl]
 assert rec['reference']==alt['reference']==ref==ar['word']+'\t'+ar['pos'] and rec['language']=='en' and rec['family']=='et11:family:'+old.split(':')[2]
 assert rec['source_articles']==1 and not rec['supplementary_slots'] and len(rec['slots'])==len(ar['senses']) and ar['etymology_text'].endswith(et)
 sx=ar['senses'][sl]; exact=[NL,il,sl,ar['sha_without_newline'],sx['id']];assert so['source']==exact and so['glosses']==sx['glosses'] and so['status']=='undecided' and not so.get('model') and not so['holds']
 vs,vsh=p(V,'model=? AND reference=? AND reading=?',(old,ref,sx['id']));v=vs['underlying_source']
 assert vs['classification']=='documented_exact_grammatical_source_scope' and not vs['membership_admitted'] and not vs['frequency_changed'] and not vs['rank_changed'] and v['independent_base_proof']
 assert [v['source_edition'],v['source_line'],v['source_slot'],v['source_row_sha256'],v['source_sense']]==exact and sx['glosses']==v['source_glosses']
 assert not c.execute('SELECT 1 FROM stage643_v284_national_formation_scope_overlay WHERE census_id=? AND source_slot=?',(cid,sl)).fetchone()
 assert not c.execute('SELECT 1 FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.family=? AND m.language=? AND l.word=?',(rec['family'],'en',ar['word'])).fetchone()
 old_r={}
 for rv,e in Oraw[old].items():
  old_r[rv]={}
  for lane in R:
   _,pool=e['original_rank'][lane]
   item,=[(i,x) for i,x in enumerate(json.loads(pool)['recorded_competitors']) if x[1]==ref]
   old_r[rv][lane]=dict(archived_ordinal=item[0],archived_row=item[1],reference=ref,pool_SHA=H(pool))
 # exact source sense = formation conclusion only; does not add rank competitor or membership.
 qr=dict(census_id=cid,census_sha256=ceh,source_scope=':'.join(str(x) for x in exact[:4]),source_slot=sl,source_sense=sx['id'],source_tuple=exact,glosses=sx['glosses'],source_pos=ar['pos'],reference=ref,retired_archival_model=old,reuses_V53_exact_proof_SHA=vsh,V53_source_loci=v['independent_base_proof'],V158_census_sha256=alh,archived_scope_locks=old_r,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True)
 if active:
  assert active==son and all(ref not in lane['comparison_refs'] for lane in RANK[son].values())
  nuance=dict(agreement_adjective_parent_line=3605,agreement_adjective_parent_slot=0,agreement_adjective_parent_SHA=src[3605]['sha_without_newline'],agreement_adjective_parent_sense=src[3605]['senses'][0]['id'],not_equivalent_to_speech_sound_noun=True)
  if ar['word']=='consonantly':
   nuance.update(chain=['Latin consonans','Old French consonant','Middle English consonant','English consonant (adjective: agreement)','consonantly'],publisher_links=['https://www.ahdictionary.com/word/search.html?q=consonant','https://wehd.com/19/Consonantly.html'],notes='Outer English -ly is later than preserved consonans. Original Murray labels adjectival parent and cites agreement use in More 1532.')
  else:
   nuance.update(chain_scenarios=[['Latin consonans','English consonant (adjective: agreement)','inconsonant'],['Latin consonans','Latin inconsonans (prefix in- plus preserved consonans)','inconsonant']],publisher_links=['https://www.ahdictionary.com/word/search.html?q=consonant','https://www.collinsdictionary.com/us/dictionary/english/inconsonant','https://archli.com/dictionary/lewis-short-latin-dictionary/inconsonans-153527'],notes='British and American dictionary treatments differ in location of negative in-; neither changes the first post-root consonans formative. No claim that English negative necessarily arose natively or by direct learned borrowing.')
  qr.update(exact_formation_model=active,formation_route_status='documented_formation_admission_separate',new_source_only_operational_anchor=[model_keys['et11:membership:10892'],model_keys['et11:membership:10893'],model_keys['et11:membership:10900']],basis=nuance)
  out.append(qr)
 else:
  pp=src[13653];slots0=pp['senses'];allowed_slots=[1] if ar['word']=='misattribute' else [0,1]
  explanation='Exact lexical verb donor with documented Latin attributus/attribut- (of attribuere); not proved through the nominalized neuter attributum, -io noun attributio or -ive adjective. The frozen participial string alone is not branch identity or proof of POS-specific derivation; former prefix carrier was retired by V159. No registered authorized verbal carrier or exact anchor.'
  qr.update(exact_formation_model=None,formation_route_status='documentary_donor_proven_active_registry_unresolved',basis=explanation,independent_confirms_verbal_formation_links=['https://ahdictionary.com/word/search.html?q=attribute','https://www.oxfordlearnersdictionaries.com/us/definition/english/attribute_1','https://alatius.com/ls/index.php?l=attributus'],source_parent_readings=[dict(source_article_line=pp['line'],source_article_SHA=pp['sha_without_newline'],slot=x,reading=slots0[x]) for x in allowed_slots],distinct_active_nominal_and_adjectival_models=[nom,act,ive])
  if ar['word']=='attributable':
   z=rec['slots'][1];zz,h0=p(V,'model=? AND reference=? AND reading=?',(old,ref,z['source'][4]));assert h0=='79858625839ca00f9144f659c6e6b1ffa4b05f3804cf5acfdc41050b575aa685'
   assert zz['classification']=='hold_exact_grammatical_source_contrast' and z['status']=='prior_exact_scope_hold' and z['glosses']==['Allowed to be attributed.']
   qr['unchanged_permission_slot']=z
  blocked.append(qr)
assert len(out)==2 and len(blocked)==3
print(json.dumps(dict(reference_SQLite_SHA=pin,formation_only_rows=out,blocked=blocked,exact_owner_events=O,registered_model_scope_anchors=model_keys,live_comparison_locks=RANK,frozen_native_subset_SHA=sha(nll),Murray_original_transcription_SHA=well,old_edge_retarget_or_deletion_applied=False,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
