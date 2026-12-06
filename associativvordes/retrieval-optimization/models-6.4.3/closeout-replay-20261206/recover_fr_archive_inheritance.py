"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
RD=C('rid','latin-pivot:ridiculus','ridiculus_deverbal_adjective',10035)
SO=C('son','prefix:apart:dis','dis-')
VC=C('vac','latin-pivot:vacans','vacans_lexicalized_adjective',12314)
VS=C('vest','prefix:direction:in','in-',12579)
PD=C('ped','prefix:out:ex','ex-')
AR=C('archa','greek-pivot:archaiologia','-log-:lexical_compound',1931)
FM=C('ferr','native-compound:magnetism','magnét-:lexical_compound')
HX=C('hetero','native-compound:sexuel','sexuel:lexical_compound')
JO=C('jac','prefix:toward:ob','ob-',5614)
spec={
10036:(309291,(0,),RD,(),CN+'ridiculiser','Exact render ridiculous. Before later -iser, ridicule inherits Latin ridiculus.'),
10039:(64409,(0,),RD,(),CN+'ridiculement','Exact adverb from ridicule, earlier Latin ridiculus before -ment.'),
10040:(286647,(0,),C('rid','prefix:down:de','de-',10038),(),CN+'dérisoire','Exact in derision. Latin derisorius inherits deridere through a nominal base, first de-.'),
10418:(287398,(0,),C('sec','prefix:apart:dis','dis-'),(),CN+'dissection','Anatomical cutting, not the arterial tear homonym alone. Latin dissectio from dissecare, first dis-.'),
10552:(312076,(0,),C('sequ','prefix:under:sub','sub-'),(),CN+'subséquent','Exact following or subsequent. Latin subsequens is lexicalized participle of subsequi; first sub-.'),
10914:(311351,(0,1),C('son','latin-pivot:sonor','-or',10915),(),CN+'sonore','Sonorous, sound-producing adjective. Latin sonorus from sonor, the earlier model already documented by sonorité.'),
10917:(38478,(0,),C('son','prefix:together:con','con-',10918),(),CN+'consonne','Exact spoken consonant. Latin consona substantivized from consonus, in the con- sonare/sound branch.'),
10919:(287401,(0,),SO,(),CN+'dissonance','Dissonance in sound. Latin dissonantia from dissonans, with prior dis- on son-.'),
10924:(287411,(0,),SO,(),CN+'dissonant','Exact dissonant lexical adjective, Latin dissonans through prior dis- son-.'),
11176:(231824,(0,),C('st','prefix:direction:in','in-'),(),CN+'instant','Exact pressing/urgent adjective, not duration noun or pure participle. Latin instans from instare with in-.'),
12315:(20346,(0,),VC,(),AF+'A9V0002','Post or office vacancy, derivative of vacant per Académie, earlier Latin lexicalized vacans.'),
12319:(33623,(0,),VC,(20346,),AF+'A9V0002','Exact vacation days, lexicalized plural of vacance and not a separate first formative.'),
12437:(315163,(0,),C('ver','latin-pivot:uerax','-ax'),(),CN+'véracité','Exact truthfulness. Latin veracitas from verax; first -ax matches normalized uerax model.'),
12444:(238131,(0,),C('ver','latin-pivot:veridictum','dictum:lexical_compound'),(),CN+'verdict','Exact jury verdict; English verdict via Anglo-Norman verdit, Latin verum or vere with dictum. Relative to ver-, the first independent component is the statement.'),
3691:(238131,(0,),C('dic','latin-pivot:veridictum','verum:lexical_compound'),(),CN+'verdict','Exact jury verdict via English/Anglo-Norman verdit. Relative to dic-, the independent added element is verum/vere in the etymological expression.'),
12580:(296759,(1,),VS,(),CN+'investissement','Exact economic investment. Later -ment applies to investir with earlier in-, irrespective of special commercial vocabulary.'),
12581:(314109,(1,),C('vest','prefix:across:trans','trans-'),(),CN+'travestir','Exact disguise or conceal identity verb, not any excluded noun. Italian tra- or French transvestir carries corresponding trans-.'),
12582:(349820,(0,),VS,(),CN+'investisseur','Exact financial investor. Native investir or English investor parallel converges on Latin investire and earliest in-.'),
12946:(290628,(2,3),PD,(),CN+'expédition','Expedition/long enterprise, with Latin expeditio derived from expedire; earlier ex- before deployment noun.'),
12947:(290635,(1,),PD,(290628,),CN+'expéditionnaire','Adjective dispatched on expedition, not the clerk noun; expédition already has ex- through expedire.'),
1932:(260097,(0,),AR,(),CN+'archéologue','Exact archaeologist. Ancient archaiologos and archaiologia share archaio- with log-.'),
1933:(260223,(0,),AR,(),CN+'archéologique','Exact relating to archaeology; archéologie already includes the Greek log- compound before later -ique.'),
1934:(1438267,(0,),C('archa','greek-pivot:archaeopteryx','pteryx:lexical_compound'),(),CN+'archéoptéryx','Exact fossil bird; scientific name formed from archaios and pteryx, wing.'),
2876:(295703,(0,),C('cogn','prefix:negative:in','in-'),(),CN+'incognito','Exact adverb anonymously. Italian incognito from Latin incognitus, first in- outside the cogn base.'),
2877:(349662,(0,),C('cogn','latin-pivot:cognitio','-tio',2872),(),CN+'métacognition','Exact knowledge of one’s own cognitive processes. Later meta- on cognition, historically already cognitive noun -tio.'),
3102:(308056,(0,1),C('cre','prefix:back:re','re-',3106),(),CN+'recréer','Exact create anew, not récréer amusement. Latin recreare here combines re- with creare.'),
3104:(306134,(0,),C('cre','prefix:forward:pro','pro-',3103),(),CN+'procréation','Exact procreation via Latin procreatio/procreare, earlier pro-.'),
3221:(286058,(0,),C('cresc','prefix:away:de','de-'),(),CN+'décroissance','Decrease in the exact act/result meaning; through décroître from older decrescere, first de-.'),
3879:(911248,(0,),C('dorm','native-suffix:state:-ance','-ance'),(),CN+'dormance','Exact botanical dormancy, learned noun from dormir and nominal state formative.'),
3880:(16673,(0,),C('dorm','prefix:direction:in','in-',3881),(),CN+'endormir','Exact cause to fall asleep. Latin indormire adds in-.'),
4126:(1739961,(0,),FM,(),CN+'ferromagnétique','Exact ferromagnetic adjective, compound ferro- with magnetic; nominals of the same ferro-magnetic concept do not form another independent first model.'),
4127:(1742442,(0,),FM,(),CN+'ferromagnétisme','Exact ferromagnetism noun. Ferro- and the magnetic property furnish the same lexical compound; later abstraction does not replace it.'),
5343:(542998,(0,),C('hetero','greek-pivot:heterotrophos','trophe:lexical_compound'),(),CN+'hétérotrophe','Exact organic-nutrient adjective. Documented Greek heteros plus trophe, nourishment, relative to hetero-.'),
5344:(389259,(1,),HX,(),CN+'hétérosexuel','Exact other-sex or other-gender attraction adjective. Independent lexical partner sexuel.'),
5345:(733652,(1,),HX,(389259,),CN+'hétérosexualité','Exact heterosexually oriented attraction. The same sexual lexical component precedes nominal ending.'),
5620:(301773,(0,),JO,(),CN+'objectif','Exact concerning an object. French objet is from objectum of obicere, earlier ob-.'),
5621:(301683,(0,),JO,(301773,),CN+'objectivité','Exact objectivity or external reality. Native adjective objectif has earlier objet from obicere; first ob- remains.'),
6152:(287379,(0,),C('loc','prefix:apart:dis','dis-'),(),CN+'disloquer','Exact violently displace parts, Latin dislocare, first dis-.'),
6153:(239302,(0,),C('loc','native-compound:motif','motif:lexical_compound'),(),CN+'locomotive','Exact locomotive machine, lexicalized feminine of earlier locomotive/locomotif, compound loco and motivus.'),
6156:(298358,(0,),C('loc','latin-pivot:loco','-ō:denominal_verb',6150),(),CN+'locatif','Exact rental adjective, not grammatical case. French location has older Latin locare, before substitution of suffix.'),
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
 if n not in (10418,10914,10917,10919,10924,12946,12947,1932,3102,3104,3221,3880,4362):
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
