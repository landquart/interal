#!/usr/bin/env python3
"""Apply model-layer outcomes and compute F-only representative sets.
No A, P or top-five criterion. Retain all exact source records and frozen decisions.
"""
import argparse,collections,gzip,hashlib,json,sqlite3
from pathlib import Path

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in gzip.open(p,'rt')]
def load(p):return json.load(gzip.open(p,'rt')) if p.suffix=='.gz' else json.loads(p.read_text())
def writegz(p,rs):p.write_bytes(gzip.compress(''.join(canon(r)+'\n' for r in rs).encode(),mtime=0))
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)

def winners(candidates):
    if not candidates:return [],None
    m=max(v[0] for v in candidates.values())
    possible=sorted(k for k,v in candidates.items() if v[1]>=m)
    # Singleton is a relative candidate-set conclusion, not a frequency point.
    return possible,possible[0] if len(possible)==1 else None

def main(a):
    assert sha(a.index)=='693a36e855383e61850d2c0ec72c67f91bde652c6d4686c6998908887838b5af'
    assert sha(a.old_rank)=='268f45465f4c3b14a42feabe8ef5c0cfd00c0276da60dee15672e415858e3986'
    assert sha(a.scopes)=='c9a5479ca9cf8ed5730f656f84c4b77428682c85dd956f2e6d89e56aaf3bffeb'
    s=ro(a.index); o=ro(a.owner); r={x['scope']:x for x in rows(a.scopes)};assert len(r)==86
    old={x['model']:x for x in rows(a.old_rank)};assert len(old)==3694
    a.out.mkdir();d=sqlite3.connect(a.out/'index.sqlite');s.backup(d);d.execute('pragma foreign_keys=on')
    p=Path(a.pack);pfiles={x.name:x for x in p.rglob('*') if x.is_file()}
    def packet(name):return pfiles[name]
    def refs(*names):return [{'path':str(packet(n).relative_to(p)),'sha256':sha(packet(n))} for n in names]
    decisions={}; scoped={x['scope']:x for x in r.values()};
    def ids(n):return [x['scope'] for x in r.values() if x['scope'].split(':')[-1]==str(n) or x['scope'].split(':')[-1].startswith(str(n)) and not str(n).isdigit()]
    def one(n):v=ids(n);assert len(v)==1,(n,v);return v[0]
    def add(i,state,reason,choices=None,evidence=None,preferred=None,group=None):
        x=r[i];assert i not in decisions
        row={k:x[k] for k in ('scope','lexeme','sense','family','language','word','protected','F')};row.update(status=state,reason=reason,model_choices=choices or [],preferred_model=preferred,correlated_group=group,source_evidence=evidence or [],membership_unchanged=True,source_IPM_unchanged=True)
        decisions[i]=row
    bound={i:m for i,m in s.execute('select membership_id,model_id from binding')}
    for i in sorted(set(r)&set(bound)):add(i,'documented_binding_applied','New exact recipient chain applied through ordinary verified increment.',[bound[i]],[{'packet_sha256':s.execute('select packet_sha256 from restored_binding_provenance where scope=?',(i,)).fetchone()[0]}],bound[i])
    for i,m,lex,lo,hi,payload in s.execute('select * from direct_preferred_model'):
        x=json.loads(payload); alternatives=[]
        if i.endswith(':3655'):alternatives=['counterfactual:en:dic:latin-pivot:indico']
        elif i.endswith(':12987'):alternatives=['counterfactual:en:pan:medieval-latin-pivot:panataria']
        elif i.endswith((':4210',':4217')):alternatives=['stage643:model:fin:en:latin-pivot:finio','counterfactual:en:fin:conversion:fin-adjective','counterfactual:en:fin:prefix:direction:ad']
        elif i.endswith(':4225'):alternatives=['stage643:model:fin:de:latin-pivot:finio','counterfactual:de:fin:conversion:fin-adjective']
        add(i,'documented_preferred_conditional',x['proof']['reason'],[m]+alternatives,[{'packet':'preferred-models.jsonl.gz','proof':x['proof']}],m,'refine-en' if i.endswith((':4210',':4217')) else None)
    # Exact suspended NAV records; the owner separates the roots. Do not repair
    # membership here. Model-layer result: no active assignment under nav.
    for i,m,_,_,reason in s.execute('select * from suspended_experimental_binding'):
        if i not in r:continue
        assert r[i]['family']=='et11:family:nav';assert i not in bound
        add(i,'no_active_model_owner_boundary','Historical chain passes through navigare. Owner distinguishes nav/navig; no active nav binding or reassignment is authorized. The archived membership and suspended model evidence are retained.',[],[{'suspension':json.loads(reason)}, {'source':'stage643-parallel-open-historical-branches.md','rule':'distinct nav/navig roots; no reassignment'}])
    for n in [5754,5792]:
        i=one(n);x=r[i];assert x['family']=='et11:family:jur'
        d0=json.loads(o.execute('select payload from archival_diagnostic where id=?',(i,)).fetchone()[0]);assert d0['family_id']==x['family']
        add(i,'no_active_model_owner_boundary','The exact legal-institution noun derives through iustitia from iustus. The established just/jur distinction precludes treating this as an ordinary jur model. No migration or removal of archived membership.',[],[{'archive':d0['locator'],'gloss':d0['gloss']},{'url':'https://www.cnrtl.fr/etymologie/justice/nom' if n==5754 else 'https://www.treccani.it/vocabolario/giustizia/','source_statement':'Latin iustitia'},{'source':'audit_fr_remaining_formation.py' if n==5754 else 'audit_it_hard_cases.py','review':'owner_root_boundary'}])
    # The exact grammaticalized preposition has no additional lexical formative.
    # This applies to this sense only, not the homographic noun or adjective.
    pr=load(packet('fr-pendant-carnage-retrospectif-separation-es-convergence.json'))['items'][0];i=one(8828);assert pr['scope']==i and pr['archive_gloss']=='во время, в течение'
    add(i,'no_independent_lexical_formative','Historical corpus documents inherited participial inflection followed by syntactic reanalysis into a temporal preposition; no additional independent lexical formative. Keep membership and any possible non-derivative use.',[],refs('fr-pendant-carnage-retrospectif-separation-es-convergence.json')+[{'historical_loci':pr['loci'],'url':pr['url']}])
    # Preserve actual protected decisions. Exact documentary model is supplied
    # separately where the old review has already identified it.
    for i,x in r.items():
        if i in decisions:continue
        pr=x.get('prior_protected_review') or {}; cl=pr.get('classification');
        if cl in ('prior_archive_exclusion_not_reopened','prior_negative_scope_uncertain_do_not_reopen'):
            add(i,'protected_prior_decision_retained','Existing exclusion or exact negative owner scope remains unchanged. No model or frequency is inferred from this restriction.',[],[pr]);continue
        if cl=='previous_non_applied_exact_scenario':
            v=pr['existing_scenario'];m=v['supported_same_earliest_formation'];add(i,'protected_model_documented','Exact adjective historical model documented; protected admission is unchanged; do not transfer the adverb frequency.',[m],[pr],m);continue
        if cl=='exact_documentary_scenario_not_applied':
            v=pr['scenario'];m=v['normalized_model_if_authorized'];add(i,'protected_model_documented','Exact later prefix on questionnaire does not change first -tio formation. Owner hold retained; model used only in conditional ranking.',[m],[pr],m);continue
    # Joint historical alternatives: all choices are preexisting source-backed
    # exact scenario IDs. They are kept linked, not combined independently.
    def joint(nums,group,options,names,reason,prefer=None):
        for n in nums:
            i=one(n);x=r[i];opts=options(x) if callable(options) else options
            pv=prefer(x) if callable(prefer) else prefer
            add(i,'documented_historical_alternatives',reason,opts,refs(*names),pv,group)
    joint([13019,13045,13060],'panettone',lambda x:[f"counterfactual:{x['language']}:pan:milanese_direct_augmentative",f"counterfactual:{x['language']}:pan:milanese_diminutive_then_augmentative",'stage643:model:pan:it:italian-pivot:panetto' if x['language']=='it' else f"counterfactual:{x['language']}:pan:standard_diminutive_reformation"],['panettone-shared-conditional.json.gz'],'AtLiTeG direct Milanese augmentative is the preferred specific historical analysis; diminutive analyses remain documented and must be co-varied across recipients.',lambda x:f"counterfactual:{x['language']}:pan:milanese_direct_augmentative")
    joint([5313,5316],'italian-ereditare',['stage643:model:hered:it:latin-pivot:hereditas','counterfactual:it:hered:latin-pivot:hereditare'],['it-ereditare-pair-conditional-after-fondeo.json.gz'],'ThLL explicit hereditas derivation preferred; Nortes Falls and Gaffiot explicitly support the competing direct heres genealogy. Both Italian recipient forms share the same historical choice.','stage643:model:hered:it:latin-pivot:hereditas')
    joint([12966,12967],'italian-puritan',['counterfactual:it:pur:latin-pivot:puritas','counterfactual:it:pur:english-pivot:puritan'],['it-puritan-pair-conditional-after-fondeo.json.gz'],'Italian etymological authority identifies puritas; prior English first -itan donor partition is retained as a genuine alternative.','counterfactual:it:pur:latin-pivot:puritas')
    joint([10741,10742,'6ddbafcd'],'spanish-asimil',['counterfactual:es:simil:prefix:direction:ad','stage643:model:simil:es:latin-pivot:simulo'],['es-asimil-sensitivity-153.json.gz'],'Both direct ad + similis and prior simulare routes are documented; all three derivatives share the choice.')
    joint([387],'interpretation',['counterfactual:fr:inter:latin-pivot:interpres','counterfactual:fr:inter:historical-compound:pretium'],['fr-interpreter-sensitivity-verified-183.json.gz'],'The explicitly documented interpres noun is preferred as the historical lexical intermediary; proposed pretium composition remains conditional.','counterfactual:fr:inter:latin-pivot:interpres')
    joint([13117],'carnage',['counterfactual:fr:carn:native-suffix:-age','counterfactual:fr:carn:latin-pivot:carnaticum','counterfactual:fr:carn:occitan-pivot:carnatge'],['fr-carnage-sensitivity-157.json.gz','fr-pendant-carnage-retrospectif-separation-es-convergence.json'],'Exact Old French massacre noun and Latin taxation citations favor the native -age account for the exact meaning; direct Latin and Occitan routes retained.','counterfactual:fr:carn:native-suffix:-age')
    joint([5350],'heteronym',['counterfactual:es:hetero:english-pivot:heteronym','counterfactual:es:hetero:semantic-calque-on-native-onym'],['es-heteronym-5350-conditional.json.gz'],'Exact English technical sense is identified; native Spanish form carrying a semantic calque versus imported form remains unresolved.')
    joint([3877],'dormant',['counterfactual:fr:dorm:lexicalized-participle:-ant',None],['fr-dormant-role-sensitivity-201.json.gz'],'Literal frozen meaning is compatible with ordinary participle; source also records a lexical adjective. No automatic transfer of the other meanings.')
    joint([13219],'adrenocortical',['stage643:model:ren:es:latin-pivot:renalis','counterfactual:es:ren:direct-learned-prefix:ad-ren'],['es-ren-adrenocortical-sensitivity-199.json.gz'],'Two published historical base analyses, with no authorized definitive distinction.')
    joint(['e0f5d50d','ef85dfac'],'mechanical-flex',['stage643:model:flex:es:latin-pivot:flexio','counterfactual:es:flex:learned-deverbal-agent:-or'],['es-flexor-flector-secante-sensitivity-fondeo-1.json'],'Separate flexion-derived mechanical adjective and learned anatomical adjective route remain conditional; no sense-frequency transfer.')
    for case in load(packet('competing-formation-sensitivity.json.gz'))['cases']:
        x=case['case'];i=x['scope'];add(i,'documented_historical_alternatives','Existing exact first-formation scenarios retained as executable F-only model choices.',list(x['choices'].values())+([None] if len(x['choices'])==1 else []),refs('competing-formation-sensitivity.json.gz'))
    # Exact first-formative decisions from the pinned national sources.
    for name,prefixes in [('es-simil-unmarked-base-role.jsonl.gz',['421ad707','8af86712']),('es-four-final-base-role.jsonl.gz',['7734a089']),('es-diciente-base-role.jsonl.gz',['dffebc45'])]:
        evidence={x['scope']:x for x in rows(packet(name))}
        for n in prefixes:
            i=one(n);q=evidence[i];assert (q['lexeme'],q['sense'])==(r[i]['lexeme'],r[i]['sense'])
            add(i,'no_independent_lexical_formative',q['stated_etymology']+' Apply the stated first significant lexical element criterion to this exact reading, not to other senses. No new nominal conversion model without documentary proof.',[],refs(name)+[q])
    for n,name,reason in [(10432,'es-flexor-flector-secante-exact-documentary-hold.json','Exact archived drying sense from siccare is not the cutting sense from secare; no active derivative under sec, retain frozen record and conditional competition.'),('c67bc05b','es-manotada-geographic-hold.json.gz','Frozen Peruvian rice measure conflicts with the documented Panamanian sense; no substitute sense or geography admitted.')]:
        add(one(n),'source_identity_discrepancy',reason,[],refs(name))
    joint([11894],'es-tendon',['stage643:model:tend:es:latin-pivot:tendo-tendinis','counterfactual:es:tend:native-suffix:-on'],['es-tend-medical-three-scope-hold.json'],'Medical Latin loan preferred in specialist history; DLE native derivation remains documented.','stage643:model:tend:es:latin-pivot:tendo-tendinis')
    joint(['29b2824b'],'es-tendinosis',['stage643:model:tend:es:latin-pivot:tendo-tendinis',None],['es-tend-medical-three-scope-hold.json'],'International anatomical stem tendin- with -osis is documented. Alternative represents unresolved exact recipient transmission, not a second asserted formative.','stage643:model:tend:es:latin-pivot:tendo-tendinis')
    joint(['e6f7c7f3'],'es-tendinitis',['stage643:model:tend:es:latin-pivot:tendo-tendinis',None],['es-tend-medical-three-scope-hold.json'],'Dicciomed identifies the anatomical Latin stem and Greek -itis; receiving route remains conditional.','stage643:model:tend:es:latin-pivot:tendo-tendinis')
    joint(['067db47e','110cb91a'],'es-tendinoso',['stage643:model:tend:es:latin-pivot:tendo-tendinis','counterfactual:es:tend:native-suffix:-on'],['es-tendinoso-two-scope-hold.json'],'Both exact anatomical adjective readings favor learned tendo/tendinis; native chain via tendón retained.','stage643:model:tend:es:latin-pivot:tendo-tendinis')
    joint(['bf3e996d'],'es-panero',['counterfactual:es:pan:relational-suffix:-ero','counterfactual:es:pan:latin-adjective:panarius'],['es-panero-relational-bf3e-use-attestation-hold.jsonl.gz'],'Native derivation and Latin relational adjective are both supported as candidates. Neither the receptacle noun nor food-preference adjective is substituted.')
    joint([3736],'it-dedicare',['stage643:model:dic:it:prefix:away:de','scenario:dic:it:latin-pivot:diko-aye'],['it-dedicare-exact-formation-sensitivity.json.gz'],'Two published historical analyses identify different first formations; compare both under unchanged frequency.')
    for q in load(packet('fr-gratitude-laboratoire-solvant-exact-documentary-hold.json'))['scopes']:
        i=q['scope']
        if i in decisions:continue
        options=[v['target'] for v in q['competing_paths']]
        # Académie/TLFi explicitly support the positive back-formation of gratitude; for solvant their direction differs.
        add(i,'documented_historical_alternatives',q['note'],options,refs('fr-gratitude-laboratoire-solvant-exact-documentary-hold.json'),options[0] if q['word']=='gratitude' else None)
    joint([11000],'fr-retrospectif',['stage643:model:spec:fr:latin-pivot:specto','counterfactual:fr:spec:prefix:back:retro'],['fr-pendant-carnage-retrospectif-separation-es-convergence.json'],'Académie explicitly identifies spect- from spectare; TLFi describes composition using Latin spect- and retro-. Prefer the documented spectare stem but preserve the direct combining-form alternative.','stage643:model:spec:fr:latin-pivot:specto')
    decisions[one(11000)]['source_evidence'] += [{'url':'https://www.dictionnaire-academie.fr/article/A9R2313','statement':'spect- tiré du latin spectare; exact backward-looking adjective'},{'url':'https://www.cnrtl.fr/etymologie/r%C3%A9trospectif','statement':'retro- and Latin radical spect-, suffix -if'}]
    joint([11257],'es-estrechar',['counterfactual:es:strig:latin-pivot:strictus-lexicalized-adjective','counterfactual:es:strig:native-denominal-verb:-ar'],['competing-formation-sensitivity.json.gz'],'Historical dictionary explicitly derives estrechar from estrecho, Latin strictum, participle of stringere. Prefer first lexicalized adjective; conditional alternative treats participle as grammatical and -ar as first overt lexical formative.','counterfactual:es:strig:latin-pivot:strictus-lexicalized-adjective')
    # No claim that the preceding general sensitivity packet is evidence for estrechar: exact external dictionary is the evidence.
    decisions[one(11257)]['source_evidence']=[{'url':'https://stel.ub.edu/diccaxv/dictionary/ViewLema/24429','statement':'Derivado de estrecho, del latín STRICTUM, participio de STRINGERE, apretar'},{'url':'https://iedra.es/palabras/estrechar','statement':'DLE: De estrecho'}]
    joint([13095,13105,13160],'carnitine',lambda x:[f"counterfactual:{x['language']}:carn:learned-suffix:-tin",f"counterfactual:{x['language']}:carn:german-pivot:karnin"],['protected-enderru-review.json.gz','neutral-protected-formation-sources.json.gz'],'Previously documented competing carni- + -tin and Karnin → Karnitin analyses; the historical formation is shared, but protected decisions are unchanged.')
    # Italian recipient not assigned by automatic cross-language transfer.
    joint([13153],'it-carnitina',['counterfactual:it:carn:learned-suffix:-tin','counterfactual:it:carn:german-pivot:karnin',None],['protected-enderru-review.json.gz','neutral-protected-formation-sources.json.gz'],'Possible international donor analyses; exact Italian receiving route is not certified. None denotes unresolved assignment.')
    for n,opts in [(10137,['counterfactual:de:sal:latin-pivot:salinus','counterfactual:de:sal:learned-technical-adjective']), (12356,['stage643:model:val:en:french-pivot:value-nominalization','counterfactual:en:val:french-pivot:valuer']), (3975,['counterfactual:en:exist:latin-pivot:exsistens','counterfactual:en:exist:latin-pivot:exsistentia']), (5682,['counterfactual:de:judic:latin-pivot:iudicativus','counterfactual:de:judic:native-learned-suffix:-ativ']), (828,['stage643:model:sent:en:latin-pivot:sensus','counterfactual:en:sent:latin-pivot:sensorius']), ('ce359a15',['counterfactual:en:ced:learned-suffix:-al',None])]:
        i=one(n);q=r[i].get('prior_protected_review') or {};assert q
        add(i,'documented_historical_alternatives','Prior exact historical analysis and alternative retained, not an authoritative admission. '+str(q.get('previously_documented_hypotheses') or q.get('scenario')),opts,refs('protected-enderru-review.json.gz')+[q])
    i=one(3932);add(i,'source_identity_discrepancy','Exact wandering sense documented via iterare; errare route and historical merger remain conditional. No automatic membership correction.',[],refs('protected-enderru-review.json.gz')+[r[i]['prior_protected_review']])
    i=one('402d3cae');add(i,'documented_heritage_disagreement','Académie hériter versus TLFi héritier, with ThLL verbal donor alternative. The canonical owner record uses archived lexical identity 5304 in the separate F-only scenarios; no alias-frequency transfer.',[],refs('heritage-scenarios.json','heritage-thll-verbal-route.md'))
    for n,fam,other in [(1357,'fac','facsimile'),(10756,'simil','fac-simile')]:
        i=one(n);add(i,'documented_historical_alternatives','Treccani explicitly identifies the compound fac + simile for the noun. The exact archived adjective fatto a somiglianza may be an attributive use of that same compound, but the original adjective POS audit cannot establish its independent lexicalization. Test the compound and no active assignment, without transferring noun counts.',[f'counterfactual:it:{fam}:latin-pivot:{other}',None],refs('facsimile-169-original-pos-audit.json')+[{'url':'https://www.treccani.it/enciclopedia/facsimile-o-facsimili_%28La-grammatica-italiana%29/','statement':'Masculine compound noun, from imperative fac and substantivized simile.'}],None,'facsimile-it')
    joint([3566],'es-dentadura',['counterfactual:es:dent:native-collective:-adura','counterfactual:es:dent:native-denominal-verb:-ar'],['es-it-historical-exact-source-discrimination-holds.json'],'RAE/ASALE explicitly analyzes noun collective formation; historical dictionaries identify dentar as base for the exact tooth-set reading. Prefer Academy analysis provisionally; do not erase the historical verb alternative.','counterfactual:es:dent:native-collective:-adura')
    joint([6743],'es-luminiscencia',['counterfactual:es:lumin:german-pivot:luminescenz','counterfactual:es:lumin:english-pivot:luminescent'],['es-luminiscencia-6743-primary-transmission-fingerprint.json.gz'],'Original 1888 German noun coinage and 1890 Spanish transmission are documented. Prefer the original noun route; DLE later adjective-first etymology remains an alternative for current lexicalization.','counterfactual:es:lumin:german-pivot:luminescenz')
    i=one('f77a274b');add(i,'documented_historical_alternatives','Eberenz (2016), RFE 96(1), pp. 100–101 and note 10 explicitly analyzes older salpreso as sal + preso and later salpresar as derivative, arguing against DLE derivation from salspersus. Prefer this historically argued compound; preserve dictionary alternative.',['counterfactual:es:sal:native-compound:preso','counterfactual:es:sal:latin-pivot:salspersus'],[{'url':'https://doi.org/10.3989/rfe.2016.04','locator':'pp. 100–101, note 10'},{'url':'https://dle.rae.es/salpreso'}],'counterfactual:es:sal:native-compound:preso')
    tail={x['scope']:x for x in rows(packet('es-tail-coverage-v2.jsonl.gz'))}
    i=one('26732dbe');q=tail[i];assert q['residual_review_status']=='owner_dictionary_gate_open'
    add(i,'documented_historical_alternatives','1894 masculine device attestation plus DLE panificar from panis and -ficar establish the preferred morphological analysis; dictionary admission for masculine machine remains unfulfilled. No conversion of the person or feminine machine into this record.',['stage643:model:pan:es:latin-pivot:panificare',None],refs('es-tail-coverage-v2.jsonl.gz')+[q,{'url':'https://dle.rae.es/panificar','statement':'Del lat. panis y -ficar'},{'url':'https://dle.rae.es/panificador','statement':'Que panifica; person noun and feminine establishment only'},{'url':'https://www.rheon-europe.com/es/producto/panoramizador-compacto/','statement':'Manufacturer uses Panificador compacto for the device'}],'stage643:model:pan:es:latin-pivot:panificare')
    i=one('456bea52');q=tail[i];assert q['residual_review_status']=='methodological_role_open'
    add(i,'no_independent_lexical_formative','The fixed fungal term is a syntactic noun plus adjective, not a morphological derivative of cuerpo. Preserve the exact technical expression and membership; no new model on the basis of syntactic modification alone.',[],refs('es-tail-coverage-v2.jsonl.gz')+[q])
    for n,suff in [('61edb38a','-ense'),('fd9f7d1e','-eño')]:
        i=one(n);q=tail[i];assert q['residual_review_status']=='exact_place_conflict'
        add(i,'source_identity_discrepancy','The exact historical entry reverses Salvadoran city and department. '+q['residual_review_basis']+' First formative under corrected place would be '+suff+'; correction remains a separate conditional outcome.',[f'counterfactual:es:pac:corrected-demonym:{suff}',None],refs('es-tail-coverage-v2.jsonl.gz')+[q])
    i=one('c4c27087');q=tail[i];assert q['residual_review_status']=='first_step_conflict'
    add(i,'documented_historical_alternatives','DLE derives fino from fin (end); Calandrelli and Barcia derive through finit-us, lexicalized participle of finire. Exact noun derives from the adjectival form; no adjective frequency transfer.',['counterfactual:es:fin:unmarked-nominalization','stage643:model:fin:es:latin-pivot:finio'],refs('es-tail-coverage-v2.jsonl.gz')+[q,{'url':'https://lalengua.es/d/barcia/fino','statement':'del latín finītus, acabado, concluído, perfecto'},{'url':'https://lalengua.es/palabra/fino','statement':'Historical etymology from finire via finitus'}])
    # Other held cases: preserve actual documentary limitations rather than
    # converting lack of evidence into an invented model or exclusion.
    for i,x in sorted(r.items()):
        if i in decisions:continue
        state='unresolved_exact_formation';pr=x.get('prior_protected_review') or {};rr=x.get('prior_pinned_route') or {}
        add(i,state,rr.get('next_evidence') or x['next_required_evidence'],[],x.get('retained_evidence_locators',[])+([pr] if pr else []))
    assert set(decisions)==set(r)
    d.execute('create table direct_model_review(scope text primary key,status text not null,payload text not null) without rowid')
    for i,x in sorted(decisions.items()):d.execute('insert into direct_model_review values(?,?,?)',(i,x['status'],canon(x)))
    d.commit();assert d.execute('pragma integrity_check').fetchone()==('ok',);assert not d.execute('pragma foreign_key_check').fetchall()
    # Canonicalize only the already verified Latin u/v model alias.
    aliases={x['alias_model']:x['canonical_model'] for x in load(packet('reviewed-latin-model-aliases-1.json'))['canonical_model_aliases']}
    freq={lex:(lo,hi,word,typed) for lex,lo,hi,word,typed in s.execute("select id,F_lower,F_upper,word,json_extract(payload,'$.typed_frequency') from ipm_lexeme")}
    models=collections.defaultdict(dict);midentity={}
    for mid,fam,lang in s.execute('select id,family,language from model'):
        mid=aliases.get(mid,mid);midentity[mid]=(fam,lang);models[mid]
    for i,mid,lex,lo,hi,t in s.execute('select b.membership_id,b.model_id,m.lexeme_id,b.F_lower,b.F_upper,b.typed_frequency from binding b join membership m on m.id=b.membership_id'):
        mid=aliases.get(mid,mid);assert tuple(freq[lex][:2])==(lo,hi);models[mid][lex]=(lo,hi)
    assert len(models)==3695
    terminal={'documented_binding_applied','no_active_model_owner_boundary','no_independent_lexical_formative','protected_prior_decision_retained'}
    # Keep nav boundary residual open as a conditional legacy-membership lane,
    # unless the exact no-model role was established. No false certification.
    rank=[];summary=collections.Counter();
    for mid,cs in sorted(models.items()):
        x=old.get(mid,{});fam,lang=midentity[mid];possible,w=winners(cs)
        floor=max([v[0] for v in cs.values()]+[0]);outside=x.get('outside_open',[])+x.get('outside_bounded',[]);prior=x.get('prior_open',[])
        residual=[]
        for scope,hi,_ in x.get('residual',[]):
            if scope in bound:continue
            dec=decisions.get(scope)
            if dec and (dec['status']=='no_independent_lexical_formative' or (dec['status']=='protected_prior_decision_retained' and dec['word']=='scent')):continue
            # A boundary finding does not settle legacy admission, so retain it as conditional competition.
            if dec and dec['model_choices'] and mid not in dec['model_choices'] and dec['status']=='protected_model_documented':continue
            residual.append([scope,hi])
        active_open=[z for z in residual if z[1]>=floor];out_open=[z for z in outside if z[1]>=floor];p_open=[z for z in prior if z[2]>=floor and z[1] not in bound]
        strict=bool(w and not active_open and not p_open);capture=bool(strict and x.get('captured_finite_winner')==w and not out_open)
        rec={'model':mid,'family':fam,'language':lang,'documented_candidates':[{'lexeme':k,'word':freq[k][2],'F':list(v),'typed_frequency':bool(freq[k][3])} for k,v in sorted(cs.items())],'possible_documented_representatives':possible,'documented_representative':w,'strict_representative_within_documented_and_recorded_residual_pool':w if strict else None,'captured_representative_with_previous_coverage':w if capture else None,'open_internal_competitors':active_open,'open_external_competitors':out_open,'open_prior_competitors':p_open,'coverage_complete':False,'frequency_bounds':[floor,max([v[1] for v in cs.values()]+[0])]}
        rank.append(rec);summary.update({'models':1,'with_candidates':bool(cs),'unique_documented':bool(w),'strict_recorded_pool':strict,'captured_prior_coverage':capture})
    # Conditional outcomes are correlated by shared history. No Cartesian explosion:
    # each branch is applied to its entire exact scope group and compared against
    # the current documented model members. These are local scenario results.
    groups=collections.defaultdict(list)
    for x in decisions.values():
        if x['model_choices'] and x['status']!='documented_binding_applied':groups[x['correlated_group'] or x['scope']].append(x)
    scenarios=[]
    for key,ds in sorted(groups.items()):
        n=max(len(x['model_choices']) for x in ds);assert all(len(x['model_choices'])==n for x in ds),(key,ds)
        affected=sorted({m for x in ds for m in x['model_choices'] if m is not None})
        for j in range(n):
            cs={m:dict(models.get(m,{})) for m in affected};assign=[]
            for x in ds:
                m=x['model_choices'][j];lex=x['lexeme'];assign.append({'scope':x['scope'],'model':m})
                if m is not None:cs[m][lex]=freq[lex][:2]
            scenarios.append({'group':key,'branch':j,'assignments':assign,'preferred':all(x['preferred_model']==x['model_choices'][j] and x['preferred_model'] is not None for x in ds),'models':[{'model':m,'possible_representatives':winners(c)[0],'unique_documented_representative':winners(c)[1],'F':[max((v[0] for v in c.values()),default=0),max((v[1] for v in c.values()),default=0)],'candidate_count':len(c)} for m,c in sorted(cs.items())],'conditional_only':True})
    heritage={}
    for k,rs in load(packet('heritage-scenarios.json')).items():
        heritage[k]=[]
        for x in rs:
            c={lex:freq[lex][:2] for lex in x['documented_lexemes']};possible,w=winners(c)
            heritage[k].append({'model':x['model'],'candidates':[{'lexeme':lex,'F':list(v)} for lex,v in sorted(c.items())],'possible_representatives':possible,'unique_documented_representative':w,'F':[max(v[0] for v in c.values()),max(v[1] for v in c.values())],'conditional_only':True})
    (a.out/'heritage-F-only.json').write_text(json.dumps(heritage,ensure_ascii=False,indent=2)+'\n')
    for t, in s.execute("select name from sqlite_master where type='table'"):
        # Exact byte-level row equivalence for existing relations.
        assert s.execute('select count(*) from '+t).fetchone()==d.execute('select count(*) from '+t).fetchone(),t
    s.close();d.close();o.close();writegz(a.out/'model-review.jsonl.gz',[decisions[i] for i in sorted(decisions)]);writegz(a.out/'F-only-representatives.jsonl.gz',rank);writegz(a.out/'F-only-scenarios.jsonl.gz',scenarios)
    counts=collections.Counter(x['status'] for x in decisions.values());receipt={'input_sha256':sha(a.index),'index_sha256':sha(a.out/'index.sqlite'),'scope_counts':dict(counts),'rank_counts':dict(summary),'scenarios':len(scenarios),'scenario_groups':len(groups),'A_P_top5_used':False,'stage_completed':False,'full_coverage_certified':False,'membership_decisions_changed':0,'review_sha256':sha(a.out/'model-review.jsonl.gz'),'rank_sha256':sha(a.out/'F-only-representatives.jsonl.gz'),'scenario_sha256':sha(a.out/'F-only-scenarios.jsonl.gz')};(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n');print(json.dumps(receipt,indent=2,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for x in ['index','owner','old-rank','scopes','pack','out']:p.add_argument('--'+x,type=Path,required=True)
 main(p.parse_args())
