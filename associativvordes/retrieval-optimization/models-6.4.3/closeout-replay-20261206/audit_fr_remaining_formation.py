"""French scope-specific ambiguity and follow-up paths; no decision or frequency changes."""
import collections,gzip,hashlib,json,sqlite3,sys
from pathlib import Path
w,ob,oslots,out=map(Path,sys.argv[1:])
def js(p):return json.loads(p.read_bytes())
def rows(p):
    op=gzip.open if p.suffix=='.gz' else open
    with op(p,'rt') as f:return list(map(json.loads,f))
def dig(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw=collections.defaultdict(list)
for r in rows(oslots):raw[r['word']].append(r)
owner=sqlite3.connect(ob.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
archive={i:json.loads(p) for i,p in owner.execute('select id,payload from archival_diagnostic')}
stats=js(w/'rank/receipt.json')
assert stats['inputs']['index']==dig(w/'index.sqlite')
t='https://www.cnrtl.fr/etymologie/'
a='https://www.dictionnaire-academie.fr/article/'
r='https://www.treccani.it/vocabolario/'
spec={
 'salami':('historical_first_formative_conflict',[a+'A9S0210',r+'salame/','https://www.ahdictionary.com/word/search.html?q=salami'],
  'Académie and Treccani give the noun for salt directly; AHD via salare on sale. Both satisfy the family’s sal membership criterion, but first lexical suffix versus verb can change the model.'),
 'simulateur':('exact_reading_and_historical_formative_required',[t+'simulateur',t+'simuler'],
  'The archive’s broad Spanish gloss does not disambiguate pretender from technical simulator; inspect the exact reading and the similis versus simulare donor path before assigning an older family formative.'),
 'solvant':('historical_branch_normalization_conflict',[t+'solvant',t+'dissoudre'],
  'TLFi reformation from dissolvant under solvere alters the first visible component. Confirm policy on whether productive removal of dis- preserves the earlier model or newly forms a lexical -ant on the Latin stem.'),
 'rétrospectif':('historical_first_formative_conflict',[t+'rétrospectif','https://www.cnrtl.fr/definition/r%C3%A9trospectives'],
  'Frozen article uses retro + specio; TLFi explicitly uses spect- of forms such as Latin spectare and French -if. Needed distinction: earlier lexical frequentative on spec- versus first compositional rétro-.'),
 'statique':('historical_parent_exact_required',[t+'statique'],
  'French stationary adjective derives through learned statica / Greek statikos; TLFi identifies ἵστημι family but not the exact earlier formative. Need independently anchored Greek derivation, not spelling resemblance.'),
 'régiment':('historical_first_formative_conflict',[t+'régiment','https://publikationen.badw.de/en/'],
  'Competing French route through regimen recorded by TLFi. Separately ThLL XI.2 col.736 treats Latin regimentum and regimen independently from regere. French case cannot inherit the Italian recipient choice automatically.'),
 'panettone':('historical_first_formative_conflict',[r+'panettone/','https://www.rae.es/dhle/panetone'],
  'Treccani derives dialect panattón directly from pane; the alternative via panetto puts the diminutive before the augmentative. Exact bread/cake identity is not disputed.'),
 'carnation':('historical_first_formative_conflict',[t+'carnation',r+'carnagione1/'],
  'Colour sense is Italian carnagione from carne, but French recipient is learnedly reshaped on Latin carnatio with a different old meaning. Do not select one formative without separating origin of meaning from origin of form.'),
 'carnage':('historical_first_formative_conflict',[a+'A9C0855',t+'carnage/nom'],
  'Académie and TLFi Normandy–Picardy charnage; older pinned route directly Latin carnaticum. Provençal influence is a third possible form contribution; narrower quoted route is not an exact historical model.'),
 'adrénergique':('scientific_first_formative_required',[t+'adrénaline','https://www.cnrtl.fr/definition/adr%C3%A9nergique'],
  'Need scientific formation documenting which part of adrénaline/adrenal relative to ren- persists before the neurochemical adjective; do not infer by a surface segment.'),
 'adrénalectomie':('scientific_first_formative_required',[t+'adrénal','https://www.cnrtl.fr/definition/adr%C3%A9nalectomie'],
  'Need exact physician lexical source for compositional surgery term, and whether adrenal contains earlier renalis or is formed directly as ad + ren- with later suffix.'),
 'archaïque':('historical_first_formative_conflict',[t+'archaïque',t+'archaïsme'],
  'Native suffix substitution on archaïsme versus direct archaicus/Greek archaikos analog requires distinction before accepting the exact adjective in one model.'),
 'interpréter':('historical_partnership_unresolved',[t+'interpréter',t+'interprète'],
  'The exact French lexical reading is clear; first independent element added to inter- in Latin interpres is uncertain. Avoid assigning the later French verb ending as the formative.'),
 'dormant':('grammatical_or_independent_lexical_role',[t+'dormant',t+'dormir'],
  'Archive exact qui dort could be the current present participle rendered adjectivally. Establish an independent lexical adjective for that exact slot, not a separately lexicalized figurative or nominal sense.'),
 'ferritine':('scientific_first_formative_conflict',[t+'ferritine','https://www.cun.es/diccionario-medico/terminos/ferritina'],
  'Need original French recipient and exact scientific coinage; ferrum + independent -itina is attested elsewhere and conflicts with attaching to ferrite or ferratus.'),
 'finaliser':('exact_recipient_formation_required',[t+'finaliser',a+'A9F0806'],
  'Modern task-completion reading needs its own document distinguishing French final + -iser from borrowed technical finalization; do not use endpoint/teleology reading as a homonym proxy.'),
 'flux':('historical_nominal_formative_required',[a+'A9F1101','https://logeion.org/fluxus','https://logeion.org/fluctus'],
  'Exact flow means Latin fluxus noun, not adjectival fluxus or automatic conflation with fluctus. Relationship of lexical noun first suffix still needs independently justified normalization.'),
 'reflux':('depends_on_frozen_first_formative_of_flux',[t+'reflux',a+'A9F1101'],
  'The French re- on flux is explicit; if flux already has an earlier lexical formative, apply the same verified parent only after flux is resolved.'),
 'gratitude':('historical_first_formative_conflict',[t+'gratitude',t+'ingratitude'],
  'The literal formation can be regressive from ingratitude or a learned gratitude formation. For both, direct gratus and the lexical ancestor of ingratitude must be compared before choosing the first independent component.'),
 'judiciaire':('historical_first_formative_conflict',[t+'judiciaire','https://www.alatius.com/ls/index.php?met=up&ord=iudicum'],
  'Frozen lexicographic extraction ties Latin judiciarius to judico; Lewis–Short explicitly lists judicium. Earlier -ium noun versus direct adjective matters.'),
 'justice':('authoritative_distinct_owner_root',[t+'justice'],
  'Latin iustitia derives from iustus. The owner already separated just and jur; preserve archive history, do not add a jur model or change the original membership.'),
 'laboratoire':('historical_first_formative_conflict',[t+'laboratoire','https://logeion.uchicago.edu/laboro'],
  'TLFi has formation from laborare supine with -oire, whereas frozen bilingual extraction gives Medieval Latin laboratorium directly from labor. Need original derivation of the exact Latin laboratory noun or a convergent first component.'),
 'luminescent':('scientific_first_formative_conflict',[a+'A9L1344',a+'A9L1343','https://onlinelibrary.wiley.com/doi/10.1002/andp.18882700703'],
  'Académie lists a learned formation on lumen and the original Wiedemann paper coins related parallel noun and adjective. Neither proves French adjective was derived from the noun; keep the two narrowly different formations until recipient evidence is recovered.'),
 'démesuré':('owner_retained_no_override',[],'Previous owner retained this exact lexical role; do not auto-promote a guessed nominal derivative or reevaluate the owner decision.'),
 'commensurable':('owner_retained_no_override',[],'Previous owner retained this exact lexical role; a borrowed branch in another language is not permission to assign or change it.'),
 'naviguer':('authoritative_distinct_owner_root',[t+'naviguer'],'Owner says nav and navig are separate roots. Keep archived evidence and exact family label; no nav model or restoration.'),
 'navigable':('authoritative_distinct_owner_root',[t+'navigable'],'Owner says nav and navig are separate roots; later -able preserves navig-. No nav reassignment.'),
 'navigabilité':('authoritative_distinct_owner_root',[t+'navigable'],'Owner says nav and navig are separate roots; later -ité preserves navig-. No nav reassignment.'),
 'circumnavigation':('authoritative_distinct_owner_root',[t+'navigation'],'Earlier navig- exists independently of circumnavigation; do not collapse into nav.'),
 'nourrir':('inherited_base_role_inconsistent_with_working_derivative',[t+'nourrir'],
  'French inherited nourrir from Latin nutrire with altered consonants, not a new lexical derivative. The archive status differs; preserve current identity and review only the role under methodology, no forced model.'),
 'pendant':('grammaticalization_not_automatic_lexical_derivative',[t+'pendant'],
  'Exact duration preposition from earlier pendre participial construction, not a hanging pendant or lexical adjective. Need explicit procedural inclusion for grammaticalized lexical role.'),
 'mortuaire':('exact_recipient_sense_and_first_formative_required',[t+'mortuaire'],
  'Archive is register of deaths, not adjective funerary and not the earlier ecclesiastical due. Distinguish the lexicalized archive use and Latin form before transferring a model.'),
 'rapporter':('historical_first_formative_required',[t+'rapporter',t+'apporter'],
  'Exact restore something to its place; later re- on apporter, but verify whether apportare history rather than independent re- on porter is demonstrated in this precise reading.'),
 'requête':('owner_retained_no_override',[t+'requête'],'Exact apparent alias may have natural Latin derivation; no automatic override of retained prior eligible scope.'),
 'questionnaire':('owner_retained_no_override',[t+'questionnaire'],'Exact questionnaire owner role retained. Other languages’ questionnaire derivatives are not substitutes for the French owner scope.'),
 'héritage':('adjudicated_preserved_three_scenarios',[a+'A9H0542',t+'héritage'],'Both requested branches plus ThLL early Latin variant have been replayed; top-five is not globally certified.')
}
result=[]
for x in rows(w/'plan/work.jsonl.gz'):
    if x['language']!='fr' or x['blocker']=='base_role_proven_model_gate_not_changed':continue
    status,links,notes=spec.get(x['word'],('no_review_claim',[],'No new determination in this audit. Consult exact locked source and verified admissions.'))
    d=archive.get(x['scope'],{})
    pivot=raw.get(x['word'],[])
    result.append(dict(scope=x['scope'],lexeme=x['lexical_identity'],sense=x['sense'],family=x['family'],word=x['word'],
      status=status,archive_gloss=d.get('gloss'),archive_role=d.get('effective_state'),archive_locus=d.get('locator'),
      raw_dictionary_loci=[dict(line=z['line'],raw_sha256=z['raw'],trimmed_sha256=z['trim'],pos=z['pos']) for z in pivot],
      source_links=links,reason=notes,F=x['frequencies']['F_lexeme'],finite_comparison=x['finite_comparison'],
      finite_comparison_counts=x['finite_comparison_counts'],possible_top_five_effect=x['possible_top_five_effect'],
      retained_for_full_index=True,changes_membership=False,model_applied=False))
doc=dict(index_sha256=stats['inputs']['index'],counts=dict(collections.Counter(x['status'] for x in result)),
         residual_scope_review=result,not_a_claim_of_exhaustion=True,global_certified=False)
out.write_bytes(gzip.compress((json.dumps(doc,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
