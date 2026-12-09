"""Rebase D87 independent evidence against exact frozen residual keys."""
import collections,json,pathlib,sys
import validator as v
queue,frontier,pointer,out=sys.argv[1:]
original={v.indexkey(x):x for x in v.load(queue)}
entries=v.load(frontier)[0]; left={v.indexkey(x):x for x in v.load(pointer)}
assert len(left)==52 and left.keys()<=original.keys()
assert left.keys()=={v.indexkey(x) for x in entries}
indexed={tuple(x['source'][1:3]):x for x in entries}
assert len(indexed)==len(left)
def scopes(ids): return [{**left[v.indexkey(indexed[k])], 'archived_glosses':original[v.indexkey(indexed[k])]['slot']['glosses']} for k in ids]
def packet(label,ids,route,links,blocker):
 return dict(dependency=label,scopes=scopes(ids),documented_finding=route,source_urls=links,remaining_blocker=blocker,canonical_changes=False,counted_resolution=False)
groups=[
packet('en_st_stabulum',[(44482,0),(307646,0),(307646,1),(297276,0),(625252,0),(574818,0),(578411,0),(129947,0)],
 'Kluge documents Old French stable from Latin stabulum; Lewis and Short has the exact equine shelter sense. Not the adjective stabilis. Recent support: exact stableyard at Midford Castle, independent National Trust use; Oxford splits the horse and organization senses of stablemate; TfL distinguishes railway outstabling from the main depot. Australian training documentation and an equine manual affirm exact stablehand and stableman. Do not equate this evidence with full independent coverage of all eight senses: the archived equine unstable citation remains to be retrieved. These witnesses strengthen an already identified dependency and do not provide model authority.',
 ['https://upload.wikimedia.org/wikipedia/commons/b/b5/English_etymology_-_a_select_glossary_serving_as_an_introduction_to_the_history_of_the_English_language_%28IA_englishetymology00klugiala%29.pdf#page=209','https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n45214/','https://historicengland.org.uk/listing/the-list/list-entry/1277080?section=official-list-entry','https://heritagerecords.nationaltrust.org.uk/HBSMR/MonRecord.aspx?uid=MNA113434','https://www.oxfordlearnersdictionaries.com/definition/english/stablemate','https://foi.tfl.gov.uk/FOI-0428-2122/First%20Steps%20in%20Schedule%20Compiling-%20complete%20book.pdf#page=13','https://training.gov.au/TrainingComponentFiles/RGR/RGR_R4.1.pdf#page=36','https://upload.wikimedia.org/wikipedia/commons/8/88/The_pocket_and_the_stud%3B_or%2C_practical_hints_on_the_management_of_the_stable_%28IA_pocketthestudorp00hieorich%29.pdf#page=119'],
 'No exact registered stabulum model. Never transfer stabilis or merge the eight exact scope keys.'),
packet('en_st_nautical_stade',[(126073,0)],
 'Cooper (1853) documents local Sussex usage with an exact ships landing-place gloss and Saxon analysis; Historic England independently documents the landing-place etymology. NED staithe retains possible Norse convergence. The word station in the English gloss is not a Latin statio donor.',
 ['https://gredos.usal.es/bitstream/handle/10366/125647/SC_William_Durrant_Copper_Glossary_of_the_Provincialisms_Used_in_the_County_of_Sussex_1853.pdf?isAllowed=y&sequence=2#page=66','https://historicengland.org.uk/education/schools-resources/educational-images/lifeboat-station-hastings-east-sussex-op09757','https://wehd.com/88/Staithe_sb.html'],
 'No exact eligible Germanic model; do not mark as a distinct etymon solely on different immediate donor.'),
packet('en_fin_penalty_verb',[(24378,0)],
 'Century assigns this exact sense to ME finen to pay a fine, relates the separate literal finish sense to the finire route, and gives early English penalty examples. NED separately labels the relevant verb formed from fine noun, while modern Merriam-Webster acknowledges both noun derivation and continuity of Anglo-French finer from fin. All do not license transferring the unrelated finalizing verb model.',
 ['https://upload.wikimedia.org/wikipedia/commons/0/09/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt800whituoft%29.pdf#page=145','https://wehd.com/34/Fine_v2.html','https://www.merriam-webster.com/dictionary/fine'],
 'No zero-conversion model authority; location of the conversion remains open.'),
packet('en_fac_effective_gloss',[(44349,5)],
 'Giulini p.13 defines effectiveness by excluding all nonidentity elements that fix every point. The archived wording omits identity and the quantifier over the whole acted-on set.',
 ['https://pure.mpg.de/pubman/item/item_148091_3/component/file_2172312/0802.4341.pdf#page=13'],
 'Any independently supported alternative gloss is a successor exact scope, not a byte replacement or existing approval.'),
packet('en_st_instability_gloss',[(88286,1)],
 'Demirel explicitly admits large irreversible changes for a perturbed unstable equilibrium in one physical setting; Dostalík et al. prove a stable non-equilibrium state in a thermodynamic case. This separately supports the restricted perturbation branch and contradicts the archive’s unrestricted non-equilibrium branch.',
 ['https://www.sciencedirect.com/topics/engineering/thermodynamic-stability','https://www.mdpi.com/1099-4300/21/7/704'],
 'Conflated disjunctive glossary entry: preserve source and hold, do not claim no mathematical/physical sense.'),
packet('en_pon_expositional_gloss',[(93942,1)],
 'Merriam-Webster independently attests expositional and the explanation, exhibition, and musical base senses, not a derived adjective meaning declared openly. The first source revision (2006-01-15) already contains that separate bare gloss without an example. This is a source-specific problem, not an extraction defect.',
 ['https://www.merriam-webster.com/dictionary/exposition','https://en.wiktionary.org/w/index.php?title=expositional&oldid=738304'],
 'Exact historical example or independently justified glossary successor still needed.'),
packet('en_curr_literal_verb',[(81514,0)],
 'Early Philosophical Transactions and the USGS report independently give a literal physical noun. Neither attests the exact physical verb; the independently verified figurative verb is a separate scope.',
 ['https://upload.wikimedia.org/wikipedia/commons/3/3f/Philosophical_transactions_of_the_Royal_Society_of_London_%28IA_philosophicaltra1516roya%29.pdf#page=39','https://pubs.usgs.gov/circ/1984/0938/report.pdf#page=88'],
 'No evidence can be transferred from a literal noun or a figurative verb. Reopen this search only with an exact literal verbal witness.')]
seen=[v.indexkey(x) for g in groups for x in g['scopes']]
assert len(seen)==len(set(seen)) and set(seen)<=left.keys()
dst=pathlib.Path(out); dst.mkdir(exist_ok=True)
def write(name,obj):
 b=(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 (dst/name).write_bytes(b);return v.sha(b)
h=write('exact-dependency-evidence.json',groups)
write('receipt.json',dict(documented=len(original)-len(left),open=len(left),exact_held_keys_rechecked=len(seen),evidence_packet_sha256=h,canonical_changes=False,new_documented=0))
