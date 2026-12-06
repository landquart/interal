"""Reviewed French direct slots from six families, no owner-admission changes."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
# Aliases reuse independently audited first-component witnesses, not spelling alone.
A=C('ag','latin-pivot:actualis','-alis:classical_relational_adjective')
D=C('pend','prefix:away:de','de-',8831)
E=C('val','native-pivot:value','value:lexicalized_participial_noun')
S=C('spec','latin-pivot:specto','spectare_frequentative_from_specere',10992)
T=C('val','latin-pivot:ualidus','-idus',12375)
O=C('ordin','latin-pivot:ordino','-are:denominal_verb',8510)
spec={
10997:(7412,(0,1),C('spec','prefix:back:re','re-'),(),CN+'respect','Respect or regard, from Latin respectus and respicere, from specere with earlier re-.'),
10999:(240877,(0,),C('spec','prefix:forward:pro','pro-'),(),CN+'prospect','Exact view or prospect, not a potential customer. The architectural/countryside noun goes back to prospectus, prospicere.'),
11002:(397008,(0,),S,(236808,),'https://usito.usherbrooke.ca/définitions/spectaculaire','Spectaculaire from spectacle/spectaculum; spectaculum already derives from the frequentative spectare.'),
11003:(61797,(0,),C('spec','latin-pivot:spectrum','-trum',10994),(),AF+'A9S2560','Exact optical spectrometry reading. The Académie attests spectroscopie from spectroscope, which combines spectre with -scope; earlier spectrum precedes Greek addition.'),
12376:(314891,(0,),T,(),CN+'valider','Declare valid, from validare, from validus; -idus in the adjective precedes the verb.'),
12378:(289780,(0,),C('val','latin-pivot:aequivalere','aequi-:lexical_compound'),(),CN+'équivalent','Exact equal-value noun, from lexicalized aequivalens, participle of aequivalere. Earlier aequi- precedes participle and nominalization.'),
12381:(290456,(0,),E,(),AF+'A9E3104','Estimate price/value or amount, continuing Old French esvaluer formed with es-/é- on value, itself the earlier lexicalized participial noun from valoir.'),
12382:(290454,(0,),E,(290456,),AF+'A9E3103','Action of evaluating, from évaluer, which already contains earlier substantivized value; neither es-/é- nor -ation is the first formation.'),
12383:(314872,(0,),T,(314891,),CN+'validation','Validation, from valider, whose validare already derives from validus.'),
1590:(258477,(0,2),A,(),AF+'A9A0488','Current or actual/real. Late Latin actualis is expressly formed on actum, a conjugational form of agere; the adjective uses -alis.'),
1591:(258474,(0,),A,(258477,),AF+'A9A0485','State of being actual or current, not the other article’s metaphysical meaning alone. Both Latin actualitas and French actualité take the earlier actualis.'),
1595:(64459,(0,),A,(258477,),CN+'actuellement','Exactly at the present moment. The first lexical adjective is actualis; later -ment does not enter the model key.'),
1599:(307739,(0,),C('ag','prefix:back:re','re-',1587),(),CN+'réagir','Exact action on a body that acted on it. Earlier reagere or native re- + agir, confirmed prefix is the same.'),
1600:(237803,(1,2),C('ag','prefix:across:trans','trans-'),(),CN+'transaction','Commercial act/deal. Latin transactio is from transigere, first trans- on agere.'),
1601:(426067,(0,),C('ag','latin-pivot:actio','-tio',1583),(),CN+'interaction','Exact reciprocal interaction. In the ag family the immediate action already carries prior -tio before inter-. This does not change the separate inter-family act model.'),
7647:(300313,(0,),C('mod','latin-pivot:modalis','-alis',7646),(),CN+'modalité','Exact manner or quality; from modal with later -ité after Lat. modalis.'),
7648:(337441,(0,),C('mod','latin-pivot:moderor','moderor:denominal_verb',7649),(),CN+'modéré','Exact moderate person as adjective; lexicalized participle of modérer, which continues moderari already documented in this family.'),
7654:(851020,(0,),C('mod','latin-pivot:modulus','-ulus',7655),(),AF+'A9M2474','Person who modulates, not the technical apparatus. Whether through native moduler or Latin modulator, the first modulus precedes the agent formation.'),
8504:(302237,(0,),O,(302243,),CN+'ordonnée','Exact coordinate-axis reading; ordonnée is a specialized nominalization in the ordinate/ordinare line, not merely the generic participial form.'),
8508:(290813,(0,),C('ordin','latin-pivot:ordinarius','-arius',8502),(),CN+'extraordinaire','Exact remarkable/above ordinary noun. Latin extraordinarius adds extra before the already formed ordinarius; first lexical -arius remains.'),
8509:(302214,(0,),O,(302243,),CN+'ordonnance','Exact orderly disposition, not prescription or military orderly. From ordonner continuing documented Latin ordinare, before French -ance.'),
8829:(303828,(0,),C('pend','latin-pivot:pendulus','-ulus:classical_deverbal_adjective'),(),AF+'A9P1330','Exact oscillating pendulum (noun masculine). Direct pendulum or the Académie’s funependulus route both retain earlier pendulus before the scientific compound.'),
8830:(286467,(0,),D,(),AF+'A9D1468','Exact unhang, not depend on. Sources allow the native dé- with pendre or formal relation to Latin dependere; either way first separation prefix is de-, no other derivation is transferred.'),
8837:(295801,(0,1),D,(295806,286468),CN+'indépendance','Independence from indépendant, which inherits the dependence stem’s earlier de- before negative in-.'),
8838:(295806,(0,),D,(286468,),CN+'indépendant','Exact not dependent/subordinate; in- is later than the documented underlying dependere/dépendre first prefix.'),
8841:(286498,(0,),C('pend','prefix:apart:dis','dis-'),(),AF+'A9D1471','Exact spend money, from dépense continuing Latin dispensa, from dispendere. Accompanying Académie dépense entry documents the earlier dis- route.'),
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
 if n not in (10997,11002,12383,1590,1600,8837):
  assert d['gloss'] in proof['sense_slots'][slots[0]],(n,d['gloss'],proof['sense_slots'])
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
