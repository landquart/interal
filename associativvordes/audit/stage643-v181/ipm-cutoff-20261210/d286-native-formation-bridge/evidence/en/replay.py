"""Read-only V44/V52/V59 exact route reconciliation against immutable D284."""
from pathlib import Path
import hashlib,json,sqlite3,sys
D=Path(sys.argv[1]);P=Path(__file__).parent
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
pin='45c26961e37ba0a2232f918e2571dd8ba1b8739b099c2e56c56978d4a97a258d'
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
pin=sha(D)  # Outer apply enforces exact parent pins.
q=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
def p(t,w,args):
 x,=q.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone();return json.loads(x),H(x)
nl=P/'native.json';assert sha(nl)=='659be98e58f43c56cad22fc5b0c9da7aad091ef71dfa7906f0742702654ca7b6'
native={x['line']:x for x in json.loads(nl.read_bytes())}
m=lambda name:'stage643:model:'+name
C='stage643_v181_reconciled_census';O='stage643_owner_postroot_batch_model_split_history';Q='stage643_current_recorded_pool'
v44='stage643_v44_exact_disambiguated_historical_parent_scopes';v52='stage643_v52_exact_reused_physical_national_cohorts';v59='stage643_v59_exact_moderation_and_model_cohorts'
cases=[
 ('indeficient\tadj','fac:en:prefix:away:de','fac:en:latin-pivot:deficiens',1104,'a34df0bbe50f3365c1d6da6679c508ad9dc47dd6b05b78ba66aab9f0eb8b2cfe',489035,48904,v44,'9da33b9b2d6e0ca42c414520656b9e0937f9e74ac7e26c11999550ebd1b4007c',(134,161)),
 ('hydrosecurity\tnoun','cur:en:prefix:apart:se','cur:en:latin-pivot:securitas',3337,'40c57cbefc26aecb10398381c6503acec9156af415695fdc414f85fc8ea5f240',1408817,2632,v52,'5b4fa3df2517e13be2cfc99d060cc367b60670ae2f97ec6ea37fdbd1b6dc0cdf',(128,)),
 ('preremote\tadj','mov:en:prefix:back:re','mov:en:latin-pivot:remotus',741,'b06530f64576a99a8284e6e688d42bbd45dc2d97aa8b6cb9a7d0867bebdcca2c',112459,4193,v59,'fd76fc5c821fffa5db16794748dd972cdf8ef37d55c0915647d644ba5b397d70',(129,)),
 ('intervenor\tnoun','ven:en:prefix:between:inter','ven:en:prefix:between:inter',1016,'a48c7926899c60c8ac6edf1bb1605701bbe895b3609d188fb6fb29788c6a7d59',50688,35067,v44,'1d086d5866713ad12068a2d8e6928ddd6de69a46acccc2b793185146fba6c913',(127,)),
 ('malintention\tnoun','tend:en:prefix:direction:in','tend:en:latin-pivot:intentio',11849,'8c84bf76948003ffb62260339e0baa34345b975452cd160cc234a0dfddaf5ca3',1338991,46969,v52,'c30828e34c41ebe4a17bf838f097034afd22b79ee807429443bce14538dae070',(129,149,165))]
nl_pins={1408817:'9e7c0b9984eb36f172687aa93c132aa2f53dd7594b1a9dbf1290fe14fbc9338a',1338991:'f9e1b13635f3a23e2107391d0860e66521c19c5e67898be4d44ac94bd58788dc'}
contrasts={489035:[1103,1160],1408817:[3332],112459:[742,752],50688:[1001,344],1338991:[11848,11850,11856,11857]}
texts={
489035:('Latin deficere → deficiens → negative Latin indeficiens; frozen English surface in- + deficient not a proof of native formation. Rare exact theological/general absence of lack, not deficient numbers. Both source routes retain the near-root participle deficiens; no transfer to defectus or sufficiens.',[0],['https://www.gutenberg.org/cache/epub/664/pg664-images.html','https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=75','https://www.dsl.ac.uk/entry/dost/indeficient']),
1408817:('Hydro- + security in objectively protecting water resources; modern author describes transboundary geopolitical safety (closed form) and independent author the hyphenated basin-security form. Security noun path via Latin securitas, not the English adjective secure alone, financial collateral, statute guarantee, private guards, or older carelessness.',[0],['https://www.cejiss.mup.cz/the-politics-of-water-security-in-the-nile-basin-from-hydrohegemony-to-community-of-hydrosecurity','https://wires.onlinelibrary.wiley.com/doi/10.1002/wat2.1057','https://ahdictionary.com/word/search.html?q=security']),
112459:('Webster 1828 independently prints pre and remote and exact prior time/order, exemplified by earlier causation. English temporal remote is the documented adjectival descendant of Latin remotus, not verb remove or removal under old re branch. Temporal use does not authorize identity with exact archived remote distance/disconnection.',[0,1],['https://text.egwwritings.org/read/1843.598007','https://www.ahdictionary.com/word/search.html?q=remote','https://logeion.org/remotus']),
50688:('Only documented legal subreading: legal intervene plus English agent -or and -er spelling alternative; court primary explicitly analyzes inter venire. Frozen direct Latin intervenio versus back-formation from English intervention remains a carrier distinction under VEN; general sense includes more than legal. Exact temporal intervene binding not a synonym. Existing INTER family source documentation preserved separately; no inference of only one root family, exact F, or whole-slot active VEN model.',[5],['https://www.wicourts.gov/sc/opinion/DisplayDocument.pdf?content=pdf&seqNo=17484#page=9','https://www.collinsdictionary.com/dictionary/english/intervenor']),
1338991:('V52 and frozen native English morphology hypothesis mal- + purpose intention indicate intentio, not intensity or intentioned adjective. Original TLFi records exact French noun in Colbert (1657) as well as Gide (1946), older than located English usages; no independent chronology/donor statement selects direct English coinage versus whole French noun or proves French noun derivation. TLFi compound etymology explicitly applies to malintentionné adjective, not a basis to assign the separate noun. Protect both interpretations and retain existing ambiguity.',[0,1],['https://www.cnrtl.fr/definition/malintentionn%C3%A9s','https://www.cnrtl.fr/etymologie/intention'])}
def anchor(i):
 k=f'et11:membership:{i}';n,h=p('membership','id=?',(k,)); model,=q.execute('SELECT model_id FROM binding WHERE membership_id=?',(k,)).fetchone()
 assert n['documented_model']==model and n['sense']==f'et11:sense:{i}'
 _,mh=p('model','id=?',(model,))
 return {'scope':k,'model':model,'word':n['word'],'gloss':n['gloss'],'membership_SHA':h,'model_SHA':mh,'sense':n['sense'],'first_postroot_formative':n.get('first_postroot_formative')}
rows=[];bounded=[];held=[]
for ref,old0,new0,i,cid,j,par,vt,vh,rv in cases:
 old,new=m(old0),m(new0);rec,ceh=p(C,'id=?',(cid,));alt,alth=p('stage643_v158_alternate_source_census','id=?',(rec['v158_alternate_source_census_key'],));so,=rec['slots'];ar=native[j]
 assert ref==rec['reference']==alt['reference']==ar['word']+'\t'+ar['pos'] and rec['family']=='et11:family:'+old0.split(':')[0] and rec['language']=='en'
 assert so['status']=='undecided' and not so.get('model') and not so['holds'] and not rec['supplementary_slots'] and rec['source_articles']==1
 s0,=ar['senses']; exact=[NS,j,0,ar['sha_without_newline'],s0['id']];assert so['source']==exact and so['glosses']==s0['glosses']
 assert all(x['word']==ar['word'] and x['pos']==ar['pos'] for x in alt['source_articles'])
 assert not q.execute('SELECT 1 FROM stage643_v284_national_formation_scope_overlay WHERE census_id=? AND source_slot=0',(cid,)).fetchone()
 a,h=p(vt,'model=? AND reference=? AND reading=?',(old,ref,exact[-1]));assert h==vh and not a['membership_admitted'] and not a['rank_changed'] and not a['frequency_changed']
 if vt==v44:u,=a['projection_refs']
 else:u=a['underlying_source']
 assert [u['source_edition'],u['source_line'],u['source_slot'],u['source_row_sha256'],u['source_sense']]==[NS,j,0,nl_pins.get(j,exact[3]),exact[4]]
 assert u['source_glosses']==so['glosses']
 assert tuple(x[0] for x in q.execute('SELECT revision FROM '+O+' WHERE legacy_model=? ORDER BY revision',(old,)))==rv
 evs={};roster={}
 for rev in rv:
  ev,eh=p(O,'legacy_model=? AND revision=?',(old,rev));assert ev['authority']=='user_direct_correction' and not ev['comparator_arrays_copied_to_children'] and ev['no_historical_membership_or_frequency_mutation']
  assert all(t['event_sha256']==evs[t['revision']]['owner_SHA'] for t in ev['predecessor_owner_events'])
  evs[rev]=dict(owner_SHA=eh,exact_scope_routing=ev['exact_scope_routing'],legacy_model_survives=ev['legacy_model_survives'])
  roster[rev]={}
  for lane,(oldr,oldp) in ev['original_rank'].items():
   refs=[(n,t) for n,t in enumerate(json.loads(oldp)['recorded_competitors']) if t[1].split('\t')[0]==ar['word']]
   assert any(t[1]==ref for _,t in refs)
   roster[rev][lane]=dict(rank_SHA=H(oldr),pool_SHA=H(oldp),exact_original_roster_entries=refs)
 ac=anchor(i);assert ac['model']==new
 assert any(z['exact_scope_routing'].get(ac['scope'])==new for z in evs.values())
 comp={}; cm=(new,old) if new!=old else (new,)
 for mdl in cm:
  comp[mdl]={}
  for lane in ('stage643_model_rank','stage643_working_rank'):
   kk=q.execute('SELECT payload FROM '+Q+' WHERE rank_table=? AND model=?',(lane,mdl)).fetchone()
   if kk:
    s,=kk; refs=[(n,t) for n,t in enumerate(json.loads(s)['recorded_competitors']) if t[1].split('\t')[0]==ar['word']]
    comp[mdl][lane]=dict(pool_SHA=H(s),same_word_edges_retained_as_is=refs)
   else:assert j==489035 and mdl==old
 te,vo,urls=texts[j]
 ns=[{'source_edition_SHA':NS,'line':par,'raw_SHA':native[par]['sha_without_newline'],'slot':k,'sense':native[par]['senses'][k]} for k in vo]
 row=dict(census_id=cid,census_sha256=ceh,source_slot=0,source_scope=':'.join(str(x) for x in exact[:4]),source_tuple=exact,glosses=so['glosses'],source_pos=ar['pos'],reference=ref,retired_or_pre_split_archive_model=old,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,source_status_before=so['status'],v158_alternate_source_census_SHA=alth,prior_V_proof_SHA=vh,prior_V_original_loci=u.get('independent_base_proof') or u.get('independently_printed_bridges'),prior_V_raw_line_digest_including_LF=nl_pins.get(j),active_model_checked=new,active_model_anchor=ac,exact_contrast_anchors=[anchor(z) for z in contrasts[j]],owner_events=evs,original_archived_rank_receipts=roster,current_rank_receipts=comp,exact_donor_readings=ns,native_formation=ar['etymology_text'].splitlines()[-1],native_parent_origin=native[par]['etymology_text'].splitlines()[-1],analysis=te,publisher_links=urls)
 if j==50688:
  assert native[35067]['etymology_text'].endswith('Back-formation from intervention, and/or from Latin interveniō (“come between”, verb).')
  assert [f['form'] for f in ar['forms'] if 'form' in f].count('intervener')>=1 and any(x['form']=='intervenor' for x in native[334336]['forms'])
  ij='800be3d9a2afd5182342f9c95c7b83eb81be87b7a8c8869e26e950618665bac7';other,ih=p(C,'id=?',(ij,));ost,=other['slots'];assert ost['status']=='documented_formation_admission_separate' and ost['source']==exact and ost['model']==m('inter:en:latin-pivot:intervenio')
  row.update(formation_route_status='documented_only_legal_subreading_direct_carrier_scenario_whole_VEN_unresolved',exact_formation_model=None,bounded_direct_hypothesis=new,cross_family_prior={'census_id':ij,'census_SHA':ih,'model':ost['model'],'slot_unchanged':ost},other_carrier_preserved=m('ven:en:latin-pivot:interventio'))
  bounded.append(row)
 elif j==1338991:
  row.update(formation_route_status='documented_exact_purpose_semantics_transmission_unresolved',exact_formation_model=None,preserved_carrier_hypothesis=new)
  held.append(row)
 else:
  assert not q.execute('SELECT 1 FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.family=? AND m.language=? AND l.word=?',(rec['family'],'en',ar['word'])).fetchone()
  row.update(formation_route_status='documented_formation_admission_separate',exact_formation_model=new)
  rows.append(row)
assert len(rows)==3 and len(bounded)==len(held)==1
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(nl),formation_only_rows=rows,bounded=bounded,held=held,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
