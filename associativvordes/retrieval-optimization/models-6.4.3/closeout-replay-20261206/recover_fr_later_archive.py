"""Reviewed French archival formations reserved by exact reading."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
V=C('volu','prefix:out:ex','ex-',12833)
AL=C('alter','latin-pivot:alternus','-n(us)',1739)
AB=C('err','prefix:away:ab','ab-')
FX=C('flex','prefix:back:re','re-')
CR=C('clam','prefix:back:re','re-')
CD=C('clam','prefix:away:de','de-')
MD=C('ment','prefix:privative:de','de-')
L=C('liber','latin-pivot:liberalis','-alis',6027)
PG=C('pur','latin-pivot:purgo','-g-:lexical_compound')
spec={
12832:(290412,(0,),V,(),CN+'évoluer','Gradually evolve or develop. Latin evolvere first ex- with volvere.'),
12834:(296742,(0,),C('volu','prefix:direction:in','in-'),(),CN+'involution','Exact rolled-in state. Original involutio (from involvere) first in-, not the distinct medical or mathematical readings.'),
12837:(1026486,(0,),V,(290412,),CN+'évolutionnaire','Relating to evolution, follows évolution, already ex- with volvere.'),
1738:(45289,(0,1,2),AL,(),CN+'alternatif','Alternating in turn, not alternative as a policy view. Latin alternativus from alternare; earlier alternus formative -n(us) retained.'),
1741:(403010,(0,),C('alter','latin-pivot:alteritas','-itas'),(),CN+'altérité','Exact state of otherness. Late Latin alteritas formed on alter.'),
1742:(234298,(0,),C('alter','latin-pivot:altercor','-c-:lexical_verbal_formation'),(),AF+'A9A1309','Exact controversy. Latin altercatio from altercari, first lexical alternation/interlocution stem relative to alter.'),
1747:(63823,(0,),AL,(45289,),CN+'alternativement','Exact in turn, with later -ment after alternatif which retains alternus.'),
1804:(259676,(0,),C('anim','latin-pivot:animosus','-osus'),(),AF+'A9A1806','Exact persistent malice, inherited through Latin animositas from animosus; -osus precedes abstract noun ending.'),
1808:(259671,(0,),C('anim','native-suffix:doctrine:-isme','-isme'),(),AF+'A9A1804','Exact vitalistic philosophical animism from anima plus doctrine suffix -isme.'),
1809:(558956,(0,),C('anim','native-suffix:adherent:-iste','-iste'),(),AF+'A9A1805','Exact adherent of animism; dictionary attests direct learned anima derivative, not lexical derivation from French animisme despite the related meaning.'),
1811:(992399,(0,),C('anim','prefix:again:re','re-'),(),AF+'A9R0728','Restoring life, exact older verbal reading via réanimer. Independent prefix re- distinguishes from the already separate ordinary animation and animateur models.'),
2746:(307948,(0,),CR,(),CN+'réclamer','Exact plead/beseech, excluding revendication slots. Latin reclamare first re-.'),
2747:(540135,(0,),CR,(307948,),CN+'réclamation','Exact protest or claim action, Latin reclamatio/reclamare share re-.'),
2749:(133326,(0,),CD,(),CN+'déclamer','Exact recite or pronounce aloud. Latin declamare first de-.'),
2750:(285945,(0,),CD,(133326,),CN+'déclamation','Exact historical school exercise text. Declamatio with prior declamare and de-.'),
3945:(290004,(0,),C('err','native-pivot:errant','-ant:lexicalized_present_participle'),(),CN+'errant','Exact wandering/stray lexical adjective, not a conjugated form.'),
3948:(222848,(0,1,2,3,4),AB,(),CN+'aberration','Aberration in the broad archived reading; Latin aberratio, from aberrare, first ab-.'),
3949:(394949,(0,),C('err','native-suffix:action:-ance','-ance'),(),CN+'errance','Exact wandering noun derived from errer with -ance. Do not equate vogue or desire to travel with a separate historical formation.'),
3951:(16194,(0,),AB,(),CN+'aberrant','Exact differing from normal adjective; Latin aberrans from aberrare with earlier ab-.'),
4302:(308109,(0,),FX,(),AF+'A9R1213','Exact reflective adjective. Latin reflexus is the participle of reflectere; re- is earlier than the participial derivation.'),
4303:(20591,(0,),FX,(308203,),AF+'A9R1216','Exact reflected-light/sound phenomenon. Latin reflexio or French réfléchir with analog of flexion; both require earlier reflectere and re-.'),
4306:(308203,(0,),FX,(),AF+'A9R1202','Exact optical/sound reflection. Latin reflectere with re-. French remodel from fléchir retains same formation.'),
4307:(308209,(0,),FX,(308203,),AF+'A9R1205','Exact light reflector. Earlier reflectere/re- in réflecter, before device -eur.'),
5256:(42296,(0,),C('habit','latin-pivot:habitudo','-udo'),(),CN+'habitude','Exact acquired habit. Latin habitudo from habitus; relative to habit- first -udo.'),
5261:(1058,(0,),C('habit','native-pivot:habitant','-ant:lexicalized_present_participle'),(),CN+'habitant','Exact inhabitant noun, from lexicalized present participle of habiter, after family element habit-.'),
5265:(296093,(0,),C('habit','prefix:negative:in','in-',5263),(),CN+'inhabité','Exact uninhabited space substantivization; in- attaches to grammatical habité, separate from bare habitation and without changing its proof.'),
6029:(286251,(0,),C('liber','latin-pivot:libero','-are:denominal_verb',6025),(),AF+'A9D1070','Exact set free, from Christian Latin deliberare based on liberare (not classical deliberare to consider). Earlier liberare precedes de-.'),
6030:(403414,(1,),L,(),AF+'A9L0717','Exact make more liberal or free. French libéraliser derives from libéral, continuing liberalis; earlier -alis precedes -iser.'),
6031:(403413,(0,),L,(403414,),CN+'libéralisation','Exact liberalization from libéraliser, keeping first -alis of liberalis.'),
6033:(2144764,(0,),C('liber','latin-pivot:libertas','-tas',6032),(),CN+'libertarisme','Exact doctrine of libertarians from libertaire earlier liberté, Latin libertas; -isme is later.'),
7042:(286356,(0,),MD,(286362,),CN+'démence','Exact clinical noun. Latin dementia from demens; first privative de- on mens.'),
7043:(286362,(0,),MD,(),CN+'dément','Exact adjectival reading related to dementia; Latin demens already formed de- with mens.'),
9667:(306693,(0,),PG,(),CN+'purger','Exact clean/purify, not the unrelated Caribbean homonym. Latin purgare composes earlier purus with agere.'),
9671:(306684,(0,),PG,(306693,),CN+'purgatoire','Exact spiritual realm. Latin purgatorium derives from purgare, which already incorporates the pur-/agere compound.'),
10194:(310004,(0,),C('salv','latin-pivot:salus','-us:classical_salvation_noun'),(),AF+'A9S0308','Exact rescue from death or danger, not greeting. Latin salus, from salvus per Académie, gives the nominal pivot.'),
10195:(231937,(0,),C('salv','latin-pivot:salvare','-are:denominal_verb'),(),CN+'salvation','Exact spiritual salvation. Latin salvatio follows salvare on salvus, distinct from salut.'),
9268:(228087,(0,),C('port','prefix:across:trans','trans-',9267),(),CN+'transport','Transport, first action sense, from transporter with prior Latin transportare trans-.'),
9275:(305351,(0,),C('port','native-suffix:profession:-eur','-eur'),(),CN+'porteur','Exact professional bearer by native porter + -eur, not the Athabaskan language homograph.'),
9280:(557970,(2,),C('port','prefix:back:re','re-'),(),AF+'A9R1907','Exact journalist, borrowing via English reporter from earlier French reporteur, from reporter. First re- retained; technical operative meanings not substituted.'),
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
 if n not in (12832,1738,2746,2749,3945,3948,3949,10194,9268): assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
