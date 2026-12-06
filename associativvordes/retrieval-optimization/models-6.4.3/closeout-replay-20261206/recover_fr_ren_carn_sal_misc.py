"""Reviewed French derivatives in renal, carn, sal, viv, merc and homo strata."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
S=C('sal','latin-pivot:salio1','-ire:denominal_verb',10142)
V=C('viv','prefix:above:super','super-')
VC=C('viv','prefix:together:con','con-')
CR=C('carn','italian-pivot:carnelevare','levare:lexical_compound')
R=C('ren','latin-pivot:renalis','-alis:classical_relational_adjective')
H=C('homo','native-compound:sexuel','sexuel:lexical_compound')
M=C('merc','latin-pivot:mercor','mercari_denominative_verb_from_merx',7088)
spec={
10144:(4548,(0,),C('sal','latin-pivot:salarium','-arium:classical_payment_noun'),(),CN+'salaire','Exact payment for work. Latin salarium is a lexical payment noun derived from sal; the explanation does not rely on the popular claim of literal payment in salt.'),
10148:(286877,(0,),S,(),CN+'dessaler','Exact literal desalt, not nautical or figurative. Dessaler follows saler, whose first salt-denominal Latin formation is already proven.'),
10149:(604957,(0,),S,(286877,),CN+'dessalement','Exact action of desalting; the action noun follows dessaler, preserving the earlier salt-denominal verb.'),
10150:(31955,(0,),S,(),CN+'salé','Lexical adjective for salted/containing salt, not the mere conjugational verb slot; exact saler antecedent already proved.'),
12626:(59654,(0,),C('viv','latin-pivot:vivax','-ax',12625),(),AF+'A9V1030','Exact vivacity of what is lively. Latin vivacitas from vivax, whose first -ax is independently established.'),
12630:(312368,(0,),V,(),CN+'survivre','Exact survive a potentially lethal event slot. Both inherited supervivere and synchronic sur- + vivre point to the earlier super- branch.'),
12632:(531881,(0,),VC,(),AF+'A9C4109','Convivial adjective. Latin convivialis/convivalis from conviva, itself from convivere; first con- precedes nominal and adjectival developments.'),
12633:(312359,(0,),V,(312368,),CN+'survivant','Exact adjectival reading surviving another person. Lexical adjective from survivre, which already carries earlier super-.'),
12635:(57275,(0,),VC,(531881,),AF+'A9C4110','Quality of being convivial, not the Illich or interface senses. English conviviality borrowing or French analogous derivation shares convivial, inherited Latin com-/con- formation.'),
13109:(277695,(0,),C('carn','occitan-pivot:carnassier','-assier:lexical_adjectival_suffix'),(),AF+'A9C0856','Carnivorous adjective via proven Provençal carnassier/carnacier from carn. Not the separate occupational or figurative sense.'),
13113:(308402,(0,1),C('carn','latin-pivot:incarnare','in-',13112),(308406,323032),AF+'A9R1405','Reincarnation. French lexical usage or borrowing from reincarnation has earlier incarnare first in-. Later re- is not first.'),
13114:(40245,(0,),CR,(),AF+'A9C0859','Festival. Académie and Treccani concur on Italian carnevale from carnelevare, the earlier combination with levare.'),
13115:(277719,(0,),CR,(40245,),CN+'carnavalesque','Exact carnival adjective from carnaval, whose earlier Italian lexical combination with levare remains.'),
13206:(308604,(0,),R,(),AF+'A9R1666','Renal adjective via Latin renalis from renes/ren; first -alis.'),
13207:(1005409,(0,),R,(308604,),AF+'A9A0603','English adrenalin/adrenal via ad- and renal(is) with later -ine. Earliest renal adjective; published Société Chimique scientific etym note explicitly gives renal(is).'),
13208:(4222325,(0,),R,(1005409,308604),AF+'A9A0603','Adjective relating to adrénaline; source derives from adrénalin- before -ique, preserving earlier renal(is).'),
13211:(312397,(0,),R,(308604,),AF+'A9S3712','Exact above-kidneys adjective. Académie explicitly gives sur- + rénal, which already has older Latin -alis.'),
13212:(4291726,(0,),R,(312397,308604),CN+'surrénal','Adjective relating to the adrenal gland. TLFi lists it as a derivative of surrénal, preserving earlier rénal and Classical Latin -alis.'),
13213:(2612859,(0,),C('ren','native-suffix:chemical:-ine','-ine'),(),CN+'rénine','Renal enzyme term, distinct from rénal adjective; historical loan reuses Latin ren/renis with the chemical noun formative -ine.'),
5399:(417649,(1,),C('homo','greek-pivot:homologos','logos:lexical_compound',5398),(),CN+'homologie','Exact biological cognate-character reading. French homologie is through Greek homología and the corresponding homologos/logos branch.'),
5402:(1814189,(0,),C('homo','native-compound:zygote','zygote:lexical_compound'),(),CN+'homozygote','Exact identical-alleles adjective. Immediate lexical formation is homo- with zygote.'),
5403:(43303,(1,),H,(),CN+'homosexuel','Exact adjective for same-sex or same-gender attraction. French or German corresponding compound joins homo- with sexual/sexuel.'),
5404:(10424,(0,),H,(43303,),CN+'homosexualité','Exact same-sex orientation noun, modeled on German Homosexualität or via French adjectival branch. The sexual lexical component precedes the nominal ending.'),
5405:(411964,(0,),C('homo','greek-pivot:homogenes','genos:lexical_compound',5397),(),CN+'homogénéisation','Exact action of homogenizing via homogénéiser; prior homogène carries Greek genos.'),
7083:(299281,(0,),M,(),AF+'A9M1046','Exact adjective for of or pertaining to trade. The merchant branch is recorded through mercatantem, mercatare, mercatus, mercari before the adjective.'),
7084:(299303,(0,),M,(299281,),CN+'marchandise','Goods offered for sale from marchand; -ise follows the already documented Latin trade/market stem.'),
7091:(572963,(0,),C('merc','prefix:together:con','con-',7090),(),CN+'commercialisation','Exact commercialization; commercialiser already inherits commerce with con-.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr'
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j.get('etymology_texts',[])}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n not in (10150,7084) and not 13100<n<13300: assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 if n==13207:
  proof['historical_publisher']='https://new.societechimiquedefrance.fr/wp-content/uploads/2019/12/2018-435.pdf#page=6'
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
