"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
spec={
1035:(296797,(0,2),C('ven','prefix:direction:in','in-',1036),(),TL+'inventaire','Exact inventory of goods. Late Latin inventarium is based on inventus/invenire. Its earliest in- inherits the existing French ven model rather than opening a separate inventory class.'),
11451:(33165,(2,),C('tag','latin-pivot:tangens','-ens:lexicalized_present_participle'),(),TL+'tangente','Exact trigonometric tangent, not school supervisor or sabre. TLFi traces geometrical noun and adjective to Latin tangens, present participle lexicalized as the geometric line and ratio.'),
11452:(312613,(0,),C('tag','latin-pivot:tangens','-ens:lexicalized_present_participle'),(33165,),TL+'tangentiel','Exact pertaining to a tangent. TLFi connects it to tangente, while the pinned source derives from tangent; both are the same earlier Latin tangens formative.'),
11720:(284228,(0,2),C('tempor','prefix:together:con','con-'),(),TL+'contemporain','Lexical adjective of the same or present time. TLFi gives Latin contemporaneus from cum and tempus; normalized con- before tempor-.'),
11889:(290760,(0,),C('tend','prefix:outward:ex','ex-',11877),(290771,),TL+'extensible','Exact extendible. TLFi documents the French formation on the stem of extension. The parent has Latin extensio and underlying ex- on tendere, before -ible.'),
12380:(351129,(0,),C('val','prefix:before:prae','prae-',12379),(),TL+'prévalence','Exact superiority or quality of predominating, not epidemiological prevalence. TLFi derives from prévaloir, likely using Latin praevalentia; both use the earlier praevalere formation.'),
12937:(306606,(0,),C('pur','latin-pivot:puritas','-itas',9662),(),TL+'puritain','Exact religious Puritan. TLFi explicitly derives English puritan from Latin puritas, earlier -itas before later English naming element.'),
12938:(306609,(0,),C('pur','latin-pivot:puritas','-itas',9662),(306606,),TL+'puritanisme','Exact religious doctrine. TLFi derives the loan from English puritanism and puritan, which already incorporates Latin puritas.'),
13013:(302959,(0,3),C('pan','occitan-pivot:panada','-ada:denominal_food_noun'),(),TL+'panade','Exact bread soup and figurative plight; TLFi arranges both under the same borrowing from Provençal panado on pan, not the unrelated horse kick.'),
13017:(302932,(0,1),C('pan','native-suffix:occupational:-etier','-etier'),(),TL+'panetier','Exact historical officer/bread keeper plus bread trade. TLFi documents formation on pain with expanded suffix -etier and compares medieval Latin panetarius.'),
5258:(41931,(0,),C('habit','native-suffix:ecological_place:-at','-at'),(),TL+'habitat','Exact ecological place; TLFi derives this lexical noun from habiter with -at and distinguishes comparing it with medieval habitatus. No assignment to Linnaean habitat finite-verb token.'),
6737:(2704115,(0,),C('lumin','prefix:direction:in','in-',6730),(),CN+'illuminateur','Exact light-giving adjective with Latin illuminator, ultimately illuminare; assimilated il- precedes the agent-word change.'),
6964:(1075373,(0,),C('memor','latin-pivot:memoria','-ia',6958),(),CN+'mémoire','Exact autobiographical memoirs lexicalized in the plural, not an inflected token for unrelated briefs; same mémoire-memory word from Latin memoria.'),
7656:(300408,(0,),C('mod','latin-pivot:modernus','-ernus'),(),TL+'moderniser','Exact modernize. TLFi derives moderniser from moderne; moderne comes from Late Latin modernus, earlier formative on modo.'),
7657:(557636,(0,1),C('mod','latin-pivot:modernus','-ernus'),(300408,),TL+'modernisation','Exact act of modernizing; moderniser already incorporates modernus before -isation.'),
7955:(301274,(0,),C('nasc','latin-pivot:natura','-tura',7949),(),CN+'naturaliser','Exact grant citizenship; French naturaliser uses Latin naturalis built on natura, matching the existing original French -tura model.'),
8371:(350463,(0,),C('nutr','latin-pivot:nutritio','-tio',8366),(),TL+'malnutrition','Exact malnutrition, distinct from undernutrition alone. TLFi derives the English predecessor from nutrition, which already inherits Latin nutritio.'),
859:(310771,(0,1,3,4),C('sent','latin-pivot:sensibilis','-bilis',855),(),TL+'sensibilité','Exact broad ordinary sensitivity, Spanish archive gloss sensibilidad. TLFi traces the inherited general meanings to Late Latin sensibilitas formed on sensibilis. No specificity about clinical test frequency.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr' and (j.get('etymology_texts') or line in (290760,351129,306609))
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j.get('etymology_texts')}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n not in (1035,11451,11720,12937,12938,13013,13017,7955,8371,859):
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
