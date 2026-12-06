"""Reviewed exact Italian inter, reg, ag, grad archive scopes (no admission edits)."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
DM='https://dizionario.internazionale.it/parola/'
def K(f,p,c,w=None): return f+':it:'+p,c,w
C=K('inter','native-compound:act','act:lexical_compound')
U=K('inter','latin-pivot:interrumpo','rumpere:lexical_compound')
R=K('reg','latin-pivot:regio','-io:classical_action_or_result_noun')
E=K('reg','native-suffix:lexicalized_participle:-ente','-ente:lexicalized_present_participle')
D=K('reg','prefix:di','di-')
A=K('ag','prefix:back:re','re-')
G=K('grad','native-suffix:denominal-verb:-uare','-uare')
L=K('grad','native-suffix:denominal-adjective:-uale','-uale')
spec={
427:(51446,(0,),C,(),T+'interazione/','Exact physical reciprocal-forces reading. Italian inter- + azione modeled on French interaction. Methodological non-independence rule groups action and interactive variants under inter + act.'),
430:(43406,(0,),K('inter','native-compound:disciplina','disciplina:lexical_compound'),(),T+'inter/','Exact concerning multiple related disciplines; explicit inter- + disciplina with later adjectival shaping.'),
433:(107867,(0,),K('inter','english-pivot:internet','network:lexical_compound'),(),T+'internet_res-728e4298-0021-11de-9d89-0016357eee51/','Exact worldwide computer network. Treccani gives the borrowed English formation inter- + net(work), overriding the source’s loose explanatory expansion.'),
436:(54564,(1,),C,(),T+'interattivo/','Exact computer-interactive adjective, not a mere conversational sense. Formed with inter- + attivo; same first act component as interazione by the explicit independence rule.'),
437:(419704,(0,),C,(54564,),T+'interattivita/','Exact system capacity to interact, from interattivo. Later -ità follows inter + act; no distinct inter evidence.'),
441:(54576,(0,1),K('inter','native-compound:personale','personale:lexical_compound'),(),T+'interpersonale/','Exact interpersonal adjective, not an unrelated abbreviation; formed from inter- + personale.'),
443:(135212,(2,),K('inter','latin-pivot:intercipio','capere:lexical_compound'),(),T+'intercettazione/','Exact action of preventing passage. Recipient intercettazione follows intercettare from intercetto; Treccani’s intercetto article explicitly gives interceptus from intercipere = inter- + capere.'),
445:(49448,(0,),U,(),T+'interrompere/','Exact to interrupt or discontinue. Latin interrumpere explicitly combines inter- with rumpere.'),
446:(51493,(0,),U,(49448,),T+'interruzione/','Exact break in continuity, Latin interruptio from interrumpere. The earlier rumpere component is established before noun derivation.'),
9998:(335801,(0,),K('reg','latin-pivot:rectifico','-fic-:lexical_compound',9997),(422126,),T+'rettifica/','Exact correction noun following rettificare; Latin rectificare explicitly combines rectus and facere; first lexical -fic- anchored by official earlier evidence.'),
10000:(112066,(0,),K('reg','latin-pivot:rectangulus','angulus:lexical_compound',9999),(112069,),T+'rettangolare/','Exact adjective of rectangular shape; rettangolare follows rettangolo and Latin rectangulus with angulus first.'),
10008:(50166,(0,),D,(40595,),T+'direttore/','Exact adjectival directional reading in the frozen Italian source, not occupation noun. Latin director from dirigere, established earlier dis-/di- plus regere.'),
10009:(58377,(0,),D,(40595,),T+'direttiva/','Exact governing directive, not computer setting. The Italian noun from dirigere continues Latin dis-/di- plus regere.'),
12968:(17835,(0,),R,(),T+'regione/','Exact geographic region, not body part. Latin regio is a noun from regere; -io precedes Italian acquisition.'),
12969:(55754,(0,),R,(17835,),T+'regionale/','Exact pertaining to a region. Latin regionalis derives from regio, so earlier regio -io precedes -alis.'),
12970:(422331,(0,),K('reg','latin-pivot:regalis','-alis:classical_relational_adjective'),(458828,),T+'regalia/','Exact sovereign prerogative, not the cash gift. Primary entry and Latin headword preserve substantivized medieval regalia from regalis, itself rex/regis with -alis.'),
12971:(479979,(0,),E,(445654,49970),T+'reggenza/','Exact regency function. Native Italian reggenza explicitly from reggente, not French source history. The first lexicalized regency participle had already formed with -ente.'),
12972:(None,(),E,(445654,49970),T+'reggente/','Exact officeholder regent from Treccani, noun use of present participle of reggere, not merely grammatical transitive form. The full native article has the adjective only; the fixed English-edition noun scope is preserved.'),
12973:(21777,(0,),K('reg','latin-pivot:regimen','-men:classical_deverbal_noun'),(49970,),T+'regime1/','Exact political regime. Treccani directly confirms descent from Latin regimen, distinguishing French influence on pronunciation; earlier -men nominal derived from regere.'),
1633:(53645,(0,),A,(49961,),T+'reazione/','Exact response/backlash; Treccani specifies Italian reazione from reagire on agire–azione analogy, not a separate first -zione.'),
1634:(48523,(0,),K('ag','latin-pivot:activus','-iv',1631),(8381,),T+'attivita/','Exact status/action of being active. Latin activitas already contains activus; first -iv precedes -itas.'),
1644:(None,(),A,(49961,),T+'reattivo/','Exact adjective capable of reacting. Treccani gives adjective sense and derives from reagire. The frozen native extract mislabels the gloss as noun, so it is not used as adjectival attestation.'),
1645:(49961,(0,),A,(),T+'reagire/','Exact to react or react against an outside action; productive re- with agire.'),
1647:(51446,(1,2),K('ag','latin-pivot:actio','-tio',1629),(2048,),T+'interazione/','Exact mutual reciprocal action. For family ag only, Italian interazione forms from azione rather than directly agire, so earlier actio/-tio precedes later inter-. The separate family inter groups all act-related variants in one evidence model.'),
4991:(117621,(0,),L,(83604,),T+'graduale1/','Exact stepwise adjective derived from gradus, not the liturgical noun. -uale is the productive adjectival formative, before any adverbial suffix.'),
4992:(117625,(0,),G,(83604,),T+'graduare/','Exact distinguish by degrees; Treccani directly states from grado 1, not from already attested gradazione. Native denominal verbal formation -uare.'),
4993:(None,(),G,(117625,83604),DM+'graduazione','Exact De Mauro senses 1–2 (graduating and graduated scale); Treccani separately states from graduare, so earlier -uare survives -azione.'),
4994:(417321,(0,),K('grad','latin-pivot:gradiens','-ent-:lexicalized_present_participle'),(),T+'gradiente/','Exact scientific noun gradient. Italian Treccani explicitly gives Latin gradiens, present participle of gradi; lexicalization predates any competing surface grado analysis.'),
4995:(450617,(0,),K('grad','latin-pivot:degradare','de-'),(83604,),T+'degradare/','Exact remove a military rank. Late Latin degradare is formed from gradus with de-; the modern French calque belongs to separate nonmilitary senses.'),
4996:(139557,(0,),K('grad','latin-pivot:retrogradus','retro-'),(),T+'retrogrado/','Exact moving backwards, not metaphorical anti-progress. Latin retrogradus explicitly combines retro- and gradi.'),
4999:(95020,(0,),L,(117621,),T+'graduale1/','Exact in a gradual manner. Already formed graduale precedes later Italian -mente.'),
5003:(55697,(0,1),K('grad','prefix:forward:pro','pro-',4997),(),T+'progressivo/','Exact general adjective pertaining to progress or growing progressively, not music subgenre; Latin progressus is from progradi before the adjectival suffix.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values() if ln}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='it' and j['etymology_texts']
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j['etymology_texts']}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots) if line else {}
 d=b.archive(n)
 if line: assert proof['lemma']==d['word']
 if n in (427,430,433,437,443,445,446,10000,10008,10009,1634,4991,4992,4994,4995,4996,4999):
  assert d['gloss'] in proof['sense_slots'][slots[0]],(n,d['gloss'],proof['sense_slots'])
 z=b.c.execute('select payload from intake_identity where id=?',(I(n),)).fetchone()
 if z:
  loc=json.loads(z[0])['source_loci']
  matching=[x for x in loc if isinstance(x,dict) and line and x.get('raw_sha256') in (proof['raw_sha256'],proof['trimmed_raw_sha256']) and x.get('slot') in slots and x.get('pos')==proof['source_pos']]
  if n in (12968,12969,12970,12971,12973): assert matching,n
  proof['pinned_intake_loci']=matching if matching else loc
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 if n==443:proof['older_direct_witness']='https://www.treccani.it/vocabolario/intercetto/'
 if n==4993:proof['formation_publisher']=T+'graduazione/'
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
