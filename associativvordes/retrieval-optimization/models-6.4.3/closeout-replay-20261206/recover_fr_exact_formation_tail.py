"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
spec={
10420:(32883,(0,),C('sec','latin-pivot:secans','-ans:lexicalized_cutting_participle'),(),CN+'sécante','Exact geometry line; substantivized from sécant, ultimately the Latin lexical cutting present participle, not a homographic drying adjective.'),
10731:(273928,(0,1,2,3,4,5,6),C('simil','prefix:direction:ad','ad-'),(),CN+'assimiler','Archived inclusive assimilate/absorb gloss covers the documented senses of French assimiler. Latin assimilare/assimulare with ad- before any later nominalization.'),
10732:(252890,(0,),C('simil','prefix:direction:ad','ad-'),(273928,),CN+'assimilation','Exact act of assimilating, with documented French verb and earlier assimilare/assimulare ad- relation.'),
10789:(625265,(0,1),C('sol','latin-pivot:solus-ipse','ipse:lexical_compound'),(),CN+'solipsisme','Philosophical solipsism, formed on earlier solipse, Latin solus plus ipse.'),
10790:(1193903,(0,),C('sol','latin-pivot:solus-ipse','ipse:lexical_compound'),(625265,),CN+'solipsiste','Exact solipsist person. The same independently documented solus plus ipse is earlier than the agent suffix.'),
10995:(296374,(0,),C('spec','prefix:direction:in','in-',10996),(),CN+'inspecter','Exact attentive inspection; documented Latin inspectare containing in- and spectare. In- is the first non-root component here.'),
11878:(290771,(2,5,6),C('tend','prefix:outward:ex','ex-',11877),(),CN+'extension','Exact medical straightening and extension of a limb; Latin extensio preserves ex- through extendere. No frequency from other readings.'),
11885:(305917,(0,),C('tend','prefix:before:prae','prae-',11884),(),CN+'prétention','Exact claimed entitlement/design, from Latin praetentus/praetendere, first prae-.'),
12010:(40080,(0,),C('tex','latin-pivot:textilis','-ilis'),(),CN+'textile','Exact fabric, from the Latin substantivized textile, neuter of the adjective textilis, first adjectival -ilis on the textile stem.'),
12013:(305949,(0,),C('tex','prefix:before:prae','prae-'),(),CN+'prétexte','Exact pretended motive, not edged toga. The Latin noun praetextus inherits the prefix prae- from praetexere.'),
13117:(277690,(0,),C('carn','latin-pivot:carnaticum','-aticum'),(),CN+'carnage','Exact massacre, through older carnage from Low Latin carnaticum rooted in carnem. Distinct from carnation colour.'),
150:(301897,(0,),C('ocul','native-suffix:medical_specialist:-iste','-iste'),(),CN+'oculiste','Exact eye doctor; documented French learned derivation from oculus with the occupational suffix -iste.'),
2484:(305772,(0,),C('ced','prefix:away:de','de-',2494),(),CN+'prédécesseur','Exact predecessor; Latin praedecessor from decessor, ultimately de-cedere, so prae- is later.'),
3048:(295822,(0,),C('corp','prefix:direction:in','in-',3051),(),CN+'incorporer','Exact combining into one body; Latin incorporare directly on corpus with in-.'),
3052:(1051488,(0,),C('corp','prefix:opposed:anti','anti-'),(),CN+'anticorps','Exact antibody; French anti- + corps, independent of Latin corporate derivatives.'),
3364:(1004744,(0,),C('cur','compound:manu-cure','manu-:lexical_compound',3361),(),CN+'manucurer','Exact treat hands cosmetically. The same documented manucure compound precedes French conversion to the verb.'),
4623:(1060848,(0,1),C('fund','latin-pivot:fundamentum','-mentum',4619),(),CN+'fondamentalisme','Exact fundamentalism doctrine; French fondamental plus -isme, with the established fundamentum already on fundare.'),
5750:(297253,(0,),C('jur','latin-pivot:iuridicus','dic-:lexical_compound'),(),CN+'juridique','Exact pertaining to law, from Latin iuridicus. Relative to iur-, dic- of dicere is the added lexical base; do not merge root jur with just.'),
5752:(13145,(0,),C('jur','prefix:negative:in','in-',5755),(),CN+'injure','Exact personal affront. Latin iniuria through iniurius in the in- + ius/iur- branch, not a later meaning of jurist.'),
5753:(64371,(0,),C('jur','latin-pivot:iuridicus','dic-:lexical_compound'),(297253,),CN+'juridiquement','Exact adverb from juridique, which already carries the earlier iur/dic combination.'),
7719:(1109148,(0,),C('mon','latin-pivot:monitor','monitor_deverbal_adviser_noun_from_monere',7713),(),CN+'monitoring','Exact supervision. Borrowed English monitoring/to monitor from the same inherited occupational Latin monitor before English conversions.'),
7956:(301268,(0,),C('nasc','latin-pivot:natura','-tura',7949),(301274,),CN+'naturalisation','Exact acquisition of citizenship. Naturalisation via naturaliser and naturalis, which already inherits natura.'),
8080:(308586,(0,),C('neg','prefix:back:re','re-'),(),CN+'renégat','Exact religion renegade, via Occitan renegat and popular Latin renegare, re- added to negare.'),
8082:(2446905,(0,),C('neg','latin-pivot:negativus','negativus_adjective_of_negare',8081),(),CN+'négativisme','Exact pessimistic attitude from négatif, earlier Latin negativus before later -isme.'),
8505:(267839,(0,),C('ordin','prefix:together:con','con-',8506),(),CN+'coordonner','Exact coordinate actions. Co- attached to ordonner; prefix variant collapses only to the same frozen con- coordination model.'),
8507:(312032,(0,),C('ordin','prefix:under:sub','sub-'),(),CN+'subordonner','Exact place in dependence. Latin subordinare, earliest sub- in the model.'),
860:(310851,(0,),C('sent','historical-nominal-pivot:sentiment','-mentum',857),(),CN+'sentimental','Exact adjective of sentiment. Independently formed in French or English parallel follows already formed sentiment in either case.'),
8600:(303420,(0,),C('pat','latin-pivot:passio','-sio',8599),(),CN+'passionné','Exact full of passion. Passionner / passion already inherits Latin passio before the later verb and adjectival form.'),
9570:(584658,(0,),C('pugn','prefix:direction:in','in-'),(),CN+'impugner','Exact attack a judgment/act. Direct inherited Latin impugnare, in- assimilated before p.'),
9572:(308838,(0,),C('pugn','prefix:against:re','re-',9571),(),CN+'répugnance','Exact aversion, Latin repugnantia from repugnare, earlier re-.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr' and j['etymology_texts']
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j['etymology_texts']}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n not in (10731,10789,11878,13116,13117,150,4623,5831):
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
