#!/usr/bin/env python3
"""Read-only direct-root documentary gate, independent of derivative A, no membership edits or requests."""
import collections as C
import gzip, hashlib, json, sqlite3, sys
from pathlib import Path
from xml.etree import ElementTree as X
from zipfile import ZipFile

R,E,S,D,M,O=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
F={
 'index':(R/'index.sqlite','3a55ae3b6cd0e3e95997d4ccb0139117570b0931476677662ecd6129944ec5d4'),
 'rank':(R/'rank/model-audit.jsonl.gz','83c6b4a888d47db696fd24d2fa1d583be36c3c8c9d9a77d41421275560f89699'),
 'owner':(E,'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'),
 'archive':(S/'gh-15334035661.zip','8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'),
 'sealed_offline':(S/'association-targets/replay157-sealed-association-offline.jsonl.gz','bb9638b8da80e02e7de632333e7bd50e9ab586e64d1d4b2cc734d732e67eb934'),
 'method':(M,'b782d8a69c2da4e6f763ba15e02a619f2cf11d54b1e22d1265a48e277ed842ea'),
 'project_correspondences':(D/'associativvordes/normative/NATIONAL-CORRESPONDENCES.md','01add47aecee9fafdc820f11bf6e0e14a147a022e9793d686f20a1ae7dce27b0'),
 'project_exact_Regel_review':(D/'associativvordes/national-correspondence-stage-4.4/fresh-review.json','f218b466f5adf949c5f6d11b14fb19832435d61e215dcf6a62604c9b80d7456e'),
}
assert all(sha(p)==s for p,s in F.values())
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def rows(p):
 with gzip.open(p,'rt') as f:yield from map(json.loads,f)
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
with ZipFile(M) as z:
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
 root=X.fromstring(z.read('word/document.xml'))
 para=[''.join(t.text or '' for t in s.findall('.//w:t',ns)) for s in root.findall('.//w:p',ns)]
assert all(x in para[506] for x in ('regul-','regl-','regol-'))
assert 'опорные согласные' in para[504] and 'без непосредственного соответствия' in para[510] and 'без непосредственных соответствий' in para[593]
assert all(x in F['project_correspondences'][0].read_text() for x in ('exact_base','documented_allomorph','compound_component','distant_etymology'))
POS={
 ('regul','de'):(198,'Regel','regel','https://www.duden.de/rechtschreibung/Regel','Bedeutung 1; Herkunft','Regel < regel(e) < regula/regile < Latin regula; r–g–l'),
 ('regul','fr'):(210,'règle','regl','https://www.cnrtl.fr/etymologie/r%C3%A8gle','TLFi I.1, historical development','règle < regle < Latin regula; documented règl/regl-; r–g–l'),
 ('regul','es'):(224,'regla','regl','https://dle.rae.es/regla','RAE 24th ed. sense 2.a, etymology','regla < Latin regula; documented regl-; r–g–l'),
 ('regul','it'):(236,'regola','regol','https://www.treccani.it/vocabolario/regola/','norm/behaviour reading and etymology','regola < Latin regula; documented regol-; r–g–l'),
 ('alter','it'):(1766,'altro','altr','https://www.treccani.it/vocabolario/altro2/','altro² pronoun §1; etymology points to altro¹','altro < Latin alter; loss of unstressed e with l–t–r intact'),
}
NEG={
 ('regul','en'):(187,'rule','https://www.merriam-webster.com/dictionary/rule','noun prescribed rule and Word History; same source root, g no longer preserved'),
 ('alter','fr'):(1743,'autre',None,'exact original noun scope of already excluded spelling; no new homonym review, no membership transfer'),
 ('alter','es'):(1755,'otro',None,'exact original adjective scope of already excluded spelling; no new homonym review, no membership transfer'),
}
DIAG={
 ('regul','ru'):{'ordinary_semantic_cue':'правило','cue_local_note':'Different Slavic stem прав- (Шанский). This proves the non-equivalence of that cue, not absence from Russian.',
                  'cue_source':'https://terminy.info/russian-language/etymological-dictionary-of-russian-language/pravilo',
                  'additional_context':'регламент is a separate borrowed derivative and denotes institutional rules/procedure, not exact bare rule.',
                  'additional_source':'https://gramota.ru/poisk?mode=all&query=%D1%80%D0%B5%D0%B3%D0%BB%D0%B0%D0%BC%D0%B5%D0%BD%D1%82&simple=0',
                  'historical_candidate':{'forms':['регула','регул'],'source':'https://www.vasmer.narod.ru/p576.htm','locator':'Vasmer p.576, entry регула; attestation from 1635; Polish reguła ← Latin regula',
                     'state':'historically_attested_etymological_form_and_meaning_not_a_modern_root_gate_positive',
                     'reason':'No proof of modern ordinary normative reading; do not merge регулы “menstruation”, or promote archive historical witness to modern eligibility.'}},
 ('alter','en'):{'ordinary_semantic_cue':'other','cue_local_note':'Old English ōther, a Germanic lexeme; English alter (verb) and unaltered do not express bare “other”.',
                   'cue_source':'https://www.merriam-webster.com/dictionary/other'},
 ('alter','de'):{'ordinary_semantic_cue':'andere','cue_local_note':'Middle/Old High German ander, not an identifiable reflex of Latin alter; no archived base for this family/language is not evidence of absence.',
                   'cue_source':'https://www.duden.de/rechtschreibung/andere'},
 ('alter','ru'):{'ordinary_semantic_cue':'другой','cue_local_note':'Proto-Slavic drugъ; unrelated national form. Archived альтерировать is the musical verb, not bare “other”.',
                   'cue_source':'https://imwerden.de/pdf/etimologichesky_slovar_slavyanskikh_yazykov_vyp05_1978__ocr.pdf#page=132'},
}
LANG=('en','de','fr','es','it','ru')
families=('regul','alter')
proofids={f'et11:membership:{k[0]}' for k in (*POS.values(),*NEG.values())}
arc_rows={};arc_dec={};arc_c={};arc_member={}
b,c=map(db,(E,F['index'][0]))
bases=C.defaultdict(list); wanted_sids=set(proofids)
for fid,l,w,i,s,p in b.execute("select family,language,word,id,sense_id,payload from archival_diagnostic where role='base' and family in ('et11:family:regul','et11:family:alter') order by id"):
 scope=(fid.split(':')[-1],l);q=json.loads(p);assert q['effective_state']=='base_classification_only'
 wanted_sids.add(i);bases[scope].append((i,s,w,q))
with ZipFile(F['archive'][0]) as z:
 for name,dest,kind in [('source_rows',arc_rows,'membership_id'),('decisions',arc_dec,'membership_id'),('effective_memberships',arc_member,'id'),('correspondences',arc_c,'id')]:
  with z.open(f'projections/development/{name}.jsonl') as f:
   for row in map(json.loads,f):
    k=row[kind].replace(':correspondence:',':membership:')
    if k in wanted_sids:
     assert k not in dest
     dest[k]=row
assert set(arc_rows)==set(arc_dec)==set(arc_member)==wanted_sids
assert set(arc_c)=={x[0] for ls in bases.values() for x in ls}
fr=json.loads(F['project_exact_Regel_review'][0].read_bytes())
prior_regel=next(x for x in fr['rows'] if x.get('id')=='fresh:de-regel')
assert prior_regel['lemma']==prior_regel['nationalForm']=='Regel' and prior_regel['gloss']=='Rule or prescribed principle'
[(regel_cat_id,regel_payload)]=b.execute("select id,payload from catalog_decision where family='et11:family:regul' and language='de' and lemma='Regel'")
rr=json.loads(regel_payload)['original']
assert rr['linguisticStatus']=='linguistically_admissible' and rr['correspondence']['status']=='confirmed'
assert rr['gates']['nonDeformed'] and rr['semantic']['status']=='documented_path' and not rr['establishesMembership'] and not rr['workingMembership']
ranks=C.defaultdict(list)
for x in rows(F['rank'][0]):
 if x['documented_lexemes']:ranks[x['family'],x['language']].append(x)
packets=C.defaultdict(list)
for x in rows(F['sealed_offline'][0]):
 fam=x['family'].split(':')[-1];l=x['language']
 if fam not in families:continue
 word=x['common']['case']['derivative']
 matching=[r for r in ranks[x['family'],l] if r['model']==x['model']]
 assert len(matching)==1 and matching[0]['admitted_finite_winner']==x['lexeme_id'] and x['calls_performed']==0
 assert hashlib.sha256(x['common_prompt'].encode()).hexdigest()==x['common_sha256']
 assert enc(x['common'])==x['common_prompt'].encode()
 packets[fam,l].append(dict(scope=x['scope'],model=x['model'],word=word,common_prompt_sha256=x['common_sha256']))
assert sum(map(len,packets.values()))==12
cells=[]
for fam in families:
 for l in LANG:
  k=fam,l; r={'family':'et11:family:'+fam,'language':l,'target':('правило' if fam=='regul' else 'другой'),
             'current_complete_cell':False,'global_root_acceptance':False,
             'derivative_A_packets':packets[k], 'A_calls':0,'membership_changed':False,
             'documented_active_models':len(ranks['et11:family:'+fam,l]),'proofs':[]}
  for i,s,w,q in bases[k]:
   a=arc_rows[i]; raw=a['raw']; d=arc_dec[i]; memb=arc_member[i]
   assert (raw['word'],raw['language'],raw['family'],raw['sense'])==(w,l,fam,q['gloss'])
   assert (memb['id'],memb['sense_id'],memb['family_id'],memb['status'],memb['role'])==(i,s,'et11:family:'+fam,'working_included','base')
   assert d['working_decision']=='working_included'
   proof=dict(scope=i,word=w,sense=s,lexeme=q['lexeme_id'],meaning=raw['sense'],pos=raw['pos'],national_root=raw['root_match'],
      formal_chain=raw['formal_chain'],archival_row_id=a['id'],archival_locator=a['locator'],archive_previous_decision=d['id'],
      existing_archive_status='base_classification_only',documentary_sources=raw['sources'],archive_correspondence=arc_c[i])
   if k in POS and i==f'et11:membership:{POS[k][0]}':
    num,word,root,url,loc,summary=POS[k]
    assert (word,root)==(w,raw['root_match'])
    assert raw['pos']==('pron' if fam=='alter' else 'noun')
    consonants='ltr' if fam=='alter' else 'rgl'
    assert all(c0 in root for c0 in consonants)
    proof.update(lexical_evidence='sufficient_documentary_positive_direct_exact_reading',dictionary_url=url,dictionary_locator=loc,short_reason=summary)
    if k==('regul','de'):
     proof['existing_exact_project_documentary_confirmation']={'review_id':prior_regel['id'],'catalog_id':regel_cat_id,
                         'linguistic_status':rr['linguisticStatus'],'national_correspondence':rr['correspondence']['status'],
                         'establishes_membership':False}
   else:
    assert fam=='alter'
    proof.update(lexical_evidence='existing_base_classification_not_exact_target_meaning',
       short_reason='Attested different lexical role: change/not changed or musical pitch alteration, not identity contrast “other”.')
   r['proofs'].append(proof)
  if k in NEG:
   num,word,url,reason=NEG[k]; i=f'et11:membership:{num}';a=arc_rows[i]; d=arc_dec[i];m=arc_member[i];raw=a['raw']
   assert raw['word']==word and raw['family']==fam and raw['language']==l and not raw['root_match']
   assert raw['correction_status']=='removed' and d['working_decision']==m['status']=='excluded_from_working_register'
   assert d['reason']==raw['correction_reason'] and 'не сохраняется допустимый различимый корневой элемент' in d['reason']
   assert c.execute('SELECT count(*) FROM membership WHERE id=?',(i,)).fetchone()[0]==0
   r['proofs'].append(dict(scope=i,word=word,sense=m['sense_id'],lexeme=m['lexeme_id'],meaning=raw['sense'],pos=raw['pos'],
     formal_chain=raw['formal_chain'],archival_row_id=a['id'],archival_locator=a['locator'],archive_previous_decision=d['id'],
     existing_archive_status=d['working_decision'],lexical_evidence='preserve_existing_exact_formal_exclusion_no_readjudication',
     documentary_sources=raw['sources'],dictionary_url=url,short_reason=reason,
     semantic_cue_can_only_be_used_as_SWOW_target_not_index_membership=True))
  if k in DIAG:r['additional_documentary_diagnostics']=DIAG[k]
  r['direct_root_gate']={'status':'documentary_direct_positive_for_fixed_target' if k in POS else 'open_no_attested_modern_eligible_direct_equivalent_in_checked_scope',
        'positive_is_existential_not_inventory_closure':True,
        'negative_exhaustive_at_language_level':False,
        'procedure_only':('omit_derivative_A_for_this_language_and_fixed_target_if_using_documentary_direct_gate; retain_derivatives_in_index' if k in POS else
                         'remain_on_hold; do not construe a negative exact candidate or missing archiving as no other direct equivalence')}
  cells.append(r)
assert sum(len(r['proofs']) for r in cells)==14
assert sum(r['direct_root_gate']['status'].startswith('documentary_direct_positive') for r in cells)==5
assert sum(x.get('lexical_evidence','').startswith('preserve_existing') for r in cells for x in r['proofs'])==3
assert sum(len(r['derivative_A_packets']) for r in cells if r['direct_root_gate']['status'].startswith('documentary_direct_positive'))==5
o={'schema':'stage643.fixed_target_direct_correspondence_proof.v1','input_sha256':{k:v[1] for k,v in F.items()},
   'methodology_paragraphs_zero_based':[493,503,504,505,506,508,510,593,595,599,600],
   'methodology_scope':'Semantic dictionary equivalent alone is a prompt/SWOW cue. Direct-case positive also needs same whole-lemma meaning and admissible preserved etymoform; a derivative or compound component is not a standalone equal target.',
   'counts':{'language_family_cells':12,'documentary_positive_cells':5,'new_global_cell_certifications':0,'archival_exact_exclusions_preserved':3,
             'additional_archive_bases_disambiguated_not_direct':6,'offline_drafts_total':12,
             'offline_drafts_to_bypass_if_direct_gate_used':5,'offline_drafts_still_not_authorized':7,
             'external_model_calls':0,'memberships_or_models_changed':0},
   'root_note':'Even four positive cells for regul alone do not accept a hybrid root (project exact root/type and ≥35 in a remaining eligible language separately); no A or normative result produced.',
   'cells':cells}
O.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(sha(O),o['counts'])
