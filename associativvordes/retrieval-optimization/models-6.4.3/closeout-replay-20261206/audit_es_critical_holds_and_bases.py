from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';q=Path(sys.argv[1]); b=Batch(q)
p=list(map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')))
src={29627:('grat','grato',(0,1),'DLE grato is Latin gratus in both pleasant and obsolete free-of-charge adjective senses; the latter is lexical specialization, not a separately evidenced formation.'),
32633:('ver','vero',(0,1),'DLE vero2 is Latin verus in the authentic/true adjective branch. The Latin varius skin/heraldry homonym, documented under separate article loci, is excluded from this receipt.'),
153436:('ocul','óculo',(0,),'DLE óculo is directly Latin oculus in the exact round architectural window reading; root use is figuratively specialized without an attested first lexical derivation.')}
source_tables=source(T/'es.gz',set(src),pin)
by={h:i for i,(j,r,k) in source_tables.items() for h in (r,k)}
base=[]
for x in p:
 if x['language']!='es' or not x['scope'].startswith('s642:'):continue
 id=x['scope']
 if x['protected'] or id not in b.p:continue
 for lo in x['exact_article_loci']:
  i=by.get(lo[3]);
  if i is None:continue
  fam,word,senses,why=src[i]
  if x['family']!='et11:family:'+fam or x['word']!=word or lo[4] not in senses:continue
  j,h,k=source_tables[i];y=j['senses'][lo[4]];d=json.loads(b.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  assert lo in d['source_loci'] and lo[3] in (h,k) and j['word']==d['word'] and j['pos']==d['pos']
  assert y['glosses'] and not (y.get('form_of') or y.get('alt_of'))
  base.append(dict(scope=id,lexeme=d['lexeme_id'],sense=d['sense_id'],exact_locus=lo,family=d['family'],source_edition_sha256=pin,source_line=i,
   raw_sha256=h,trimmed_sha256=k,publisher='https://dle.rae.es/'+word,native_gloss=y['glosses'],stated_etymology=why,
   diagnostic_role='inherited_base_no_lexical_first_formative',preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
HOLD={
('sent','sensorial'):('historical_noun_or_participle',['lexical sensus -ūs then sensorius','participle sensus stem then -orius'],['https://dle.rae.es/sensorio','https://lalengua.es/d/echegaray/sensorio','https://www.cnrtl.fr/etymologie/sensorium','https://www.etymonline.com/word/sensory'],'Spanish DLE fixes sensorial from sensorio and Corominas French/English imitation; does not disambiguate exact Latin noun versus participial stem. Barcia marks fourth-declension lexical noun; French TLFi sensorium points to defined sensus noun; alternate Latin ancestor analysis is participial.'),
('sent','sensación'):('historical_noun_or_supine',['lexical noun sensus then sensatus then sensatio','grammatical supine of sentire then -atio'],['https://dle.rae.es/sensación','https://www.cnrtl.fr/etymologie/sensation','https://www.larousse.fr/encyclopedie/philosophie/sensation/192192','https://www.etymonline.com/word/sensation'],'Recipient borrowing from late/medieval Latin sensatio is firm; competing accounts change first derivational component, not spelling or index membership.'),
('sent','sensacional'):('historical_noun_or_supine',['earlier lexical noun sensus via sensación','earlier direct supine-based sensatio via sensación'],['https://dle.rae.es/sensacional','https://www.cnrtl.fr/etymologie/sensation','https://www.etymonline.com/word/sensation'],'National -al is attested, but attaches downstream of shared unresolved first component.'),
('ferr','ferritina'):('coinage_ferratus_or_ferrum',['Lat. ferratus first -atus','Lat. ferrum directly with -itina','analogy to existing ferratin/ferratina name'],['https://www.cun.es/diccionario-medico/terminos/ferritina','https://pmc.ncbi.nlm.nih.gov/articles/PMC4771812/','https://ndlsearch.ndl.go.jp/en/books/R100000136-I1570009749546478720','https://pmc.ncbi.nlm.nih.gov/articles/PMC11719527/'],'Same compound name attested, but original-paper catalog is not proof of explicit etymology; independent medical works give differing first components. Do not copy previous English/German model automatically.'),
('lumin','luminiscencia'):('technical_coinage_chronological_conflict',['original German Luminescenz coinage from lumen with -escenz','DLE English luminescent plus -ence followed by Spanish loan'],['https://dle.rae.es/luminiscencia','https://onlinelibrary.wiley.com/doi/10.1002/andp.18882700703','https://www.etymonline.com/word/luminescence'],'DLE establishes recipient borrowing but its claimed English noun/adjective sequence conflicts with published historical term-first chronology. Independent technical route not certified.'),
('regul','reglaje'):('branch_regla_or_reglar',['native regla plus -aje','through reglar / French régler and earlier Latin regulare before -age'],['https://dle.rae.es/reglaje','https://dle.rae.es/reglar','https://www.cnrtl.fr/etymologie/r%C3%A9glage'],'Exact pinned edition gives direct regla + -aje; DLE technical reading is worded by the action of reglar, distinct from explicit etymology; proof of reglamento branch does not close these separate slots.'),
('fund','fondeo'):('noun_before_or_after_verb',['fondo directly plus -eo','deverbal fondear plus -eo, earlier -ear'],['https://dle.rae.es/fondeo','https://dle.rae.es/fondear'],'Pinned exact noun explicitly fondo plus -eo, the Academy wording action of fondear is definitional and compatible with a different formation. Do not transfer other nautical senses or pick a model by gloss.'),
('dign','dignatario'):('pinned_distinct_direct_base',['digno with -atario directly','earlier dignidad / Latin dignitas plus agent suffix'],['https://dle.rae.es/dignatario','https://lalengua.es/palabra/dignatario'],'The exact pinned etymological field states digno plus -atario; Barcia/Echegaray expressly de dignidad. Both attach to family but encode different first derivations.'),
('flex','flexor'):('historical_participle_or_lexical_noun',['DLE grammatical Latin flexus plus -or','native pin flexión plus -or, earlier Latin flexio noun -tio'],['https://dle.rae.es/flexor','https://dle.rae.es/flexión'],'Neither flexio nor merely the medical definition proves the selected earlier relation.'),
('flex','flector'):('technical_variant_parent_unconfirmed',['same as flexor','native pin flexión plus -or'],['https://dle.rae.es/flexor','https://dle.rae.es/flexión'],'Pinned flector is lexical exact but no authoritative distinct recipient derivation found; flexor cannot establish this separate frozen form by analogy.'),
('ren','adrenocortical'):('first_compound_or_prior_adrenal',['direct ad- plus ren/o- plus cortical','technical adreno- as bound form from preformed adrenal, earlier renalis -alis'],['https://www.cun.es/diccionario-medico/terminos/funcion-adrenocortical','https://www.dictionary.com/browse/adreno','https://www.cancer.gov/espanol/publicaciones/diccionarios/diccionario-cancer/def/adrenocortical'],'Exact anatomical sense fixed by NCI; first component differs if technical adreno- is merely copied from earlier adrenal versus original Latin segmentation.'),
('manu','manotada'):('regional_sense_etymological_bridge_missing',['direct mano plus -ada for the handful','earlier manota plus -ada on strike noun sequence, first -ota'],['https://dle.rae.es/manotada'],'Pinned exact measuring/handful senses are not DLE strike sense as such; apply neither first formative to all scopes without bridging evidence.'),
('sec','secante'):('archive_reading_family_mismatch',['archive French Séchant is drying','mathematical secante cutting line from secare'],['https://dle.rae.es/secante','https://www.cnrtl.fr/definition/s%C3%A9chant'],'The mathematical term cannot model the exact archived drying reading; no membership altered pending independent authority.'),
('hetero','heterónimo'):('archive_reading_attestation_missing',['archived homograph pronounced differently','RAE different-root lexical pair or pseudonym readings'],['https://dle.rae.es/heterónimo'],'Greek heterṓnymos is documented for another sense; no exact Spanish authoritative archival-reading bridge found.'),
('pan','empanizado'):('archive_role_article_mismatch',['frozen explicit participle of empanizar','DLE Bolivian sweet lexical noun'],['https://dle.rae.es/empanizado','https://dle.rae.es/empanizar'],'Do not infer independent lexical adjective/article or move membership from canonical adjective scope to unrelated sweet noun.'),
('pan','panero'):('lexical_pos_and_donor_conflict',['Latin panarium neuter noun breadbasket','Latin panarius as other lexical class/related bread trader'],['https://dle.rae.es/panero','https://www.alatius.com/ls/index.php?l=panarius'],'Unresolved frozen adjectival scopes cannot share the independently confirmed noun-container model without exact POS and branch support.'),
('inter','interactivo'):('recipient_active_or_action',['loan from English active-branch interactive','national relationship through the Spanish interacción family'],['https://dle.rae.es/interactivo','https://dle.rae.es/interacción'],'Spanish definition by interacción does not itself document origin; English donor lexical path is not a proven recipient path.'),
('inter','interactividad'):('recipient_active_or_action',['interactive English active branch via Spanish interactivo','interaction rooted Spanish branch via interactivo'],['https://dle.rae.es/interactividad','https://dle.rae.es/interactivo'],'Exact Spanish DLE first-order derivation from interactivo established, earlier component uncertain.'),
('nav','navegar'):('owner_root_scope_not_reopened',['navigo documented historically; owner explicitly separates nav and navig'],['https://dle.rae.es/navegar'],'Existing accepted archival role retained without allocating this distinct root under nav.'),
('nav','navegador'):('owner_root_scope_not_reopened',['earlier navegar / navigo; owner explicitly separates nav and navig'],['https://dle.rae.es/navegador'],'No change to formally authorized membership, no cross-root modeling.'),
('nav','circunnavegar'):('owner_root_scope_not_reopened',['earlier navegar / navigo; owner explicitly separates nav and navig'],['https://dle.rae.es/circunnavegar'],'No change to formally authorized membership, no cross-root modeling.')
}
hold=[]
for x in p:
 if x['language']!='es':continue
 k=(x['family'].split(':')[-1],x['word'])
 if k not in HOLD:continue
 reason,alternatives,urls,why=HOLD[k]
 hold.append(dict(scope=x['scope'],family=x['family'],word=x['word'],sense=x['sense'],exact_article_loci=x['exact_article_loci'],
   status='retained_nonmutating_documentary_hold',why=why,alternatives=alternatives,source_urls=urls,hold_type=reason,
   first_component_proven=False,membership_changed=False,finite_comparison=x['finite_comparison'],possible_top_five_effect=x['possible_top_five_effect']))
assert len({x['scope'] for x in base})==len(base)==5
assert len({x['scope'] for x in hold})==len(hold) and len(hold)>=20
for tag,data in [('base',base),('holds',hold)]:
 blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(data,key=lambda y:y['scope'])).encode(),mtime=0)
 Path(sys.argv[2]+'-'+tag+'.gz').write_bytes(blob);print(tag,len(data),H(blob))
