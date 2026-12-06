"""Rebind reviewed French pan/carn entries from exact pinned source slots."""
from recover import Batch, Path, source
import sys

PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
TR='https://www.treccani.it/vocabolario/'
C=('pan:fr:prefix:together:con','com-')
P=('pan:fr:native-suffix:denominal-verb:-er','-er')
F=('pan:fr:latin-pivot:panificare','-ficare:lexical_compound')
A=('carn:fr:latin-pivot:carnalis','-alis:classical_relational_adjective')
I=('carn:fr:latin-pivot:incarnare','in-')
spec={
 13001:(283525,(0,1),C,(283402,283521),CN+'compagnie','The society/company readings. Both the inherited compania and the native compain/compagne + -ie analyses already contain the earlier Latin com- with panis.'),
 13002:(283402,(0,),C,(),CN+'compagnon/nom','Companion/comrade. Late Latin companio already attaches com- to panis.'),
 13003:(283521,(0,),C,(283402,),CN+'compagne','A companion sharing another person’s life. TLFi derives the feminine from compain, earlier com- + panis.'),
 13004:(283404,(1,2),C,(283402,),CN+'compagnonnage','Association or fellowship: suffix -age applies to compagnon after the attested com- formation.'),
 13005:(258350,(0,),C,(283402,),AF+'A9A0269','Literal accompany: Académie explicitly derives it from compain, the subject case of compagnon; a- postdates first com-.'),
 13006:(258442,(0,),C,(258350,283402),AF+'A9A0268','Action of accompanying, not music or side dish. Recipient -ment is later than com- via compain.'),
 13008:(738999,(0,),C,(258350,283402),CN+'accompagner','Person who accompanies from the lexicalized present participle; original compain retained earlier com-.'),
 13011:(20984,(0,),P,(13632,),CN+'paner','Culinary coating verb from pain, with suffix -er; not the distinct soak-in-liquid use.'),
 13012:(302910,(0,),P,(20984,13632),AF+'A9P0370','Culinary breadcrumbs. Explicit paner + -ure source route first takes pain + -er; no link to homonymous bird.'),
 13014:(302846,(0,1),F,(302850,),AF+'A8P0197','Bread-making. Panifier is a borrowing of panificare; later -fication does not precede the historical compound.'),
 13015:(302850,(0,),F,(),CN+'panifier','Transform into bread from Latin panificare, compound of panis and -ficare.'),
 13016:(674526,(0,),F,(302850,),AF+'A9P0314','Suitable for bread-making; later -able follows panifier, already from panificare.'),
 13018:(981591,(0,),('pan:fr:italian-pivot:panino','-ino'),(),TR+'panino/','Heated Italian sandwich. Borrowed from Italian panini, plural of panino; Treccani explicitly gives panino as a diminutive of pane.'),
 13020:(259932,(0,2),('pan:fr:latin-pivot:appanare','ad-'),(),AF+'A9A2070','Land endowment or exclusive prerogative via Old French apaner and Medieval Latin appanare, historical ad-/ap- on panis.'),
 13106:(280479,(0,1,2),A,(),CN+'charnel/adjectif','Fleshly/carnal adjective through Latin carnalis, explicitly formed on caro.'),
 13107:(64333,(0,1),A,(280479,),CN+'charnel/adjectif','Carnally; charnel (fem. charnelle) precedes later -ment and begins with Latin -alis.'),
 13110:(323032,(0,2,3),I,(),AF+'A9I0635','Incarnate/embody. Ecclesiastical Latin incarnare is expressly formed on caro and uses first in-; exact archived sense excludes the wound use.'),
 13111:(295630,(0,1,3),I,(323032,),AF+'A9I0634','Incarnation or embodiment. Latin incarnatio follows incarnare; the parallel direct derivation from French incarner retains that same first in-.'),
 13112:(308406,(0,1),I,(323032,),AF+'A9R1406','To reincarnate: later re- attaches to incarner already inheriting Latin in-.'),
 13118:(280500,(0,1),('carn:fr:latin-pivot:carnarium','-arium:classical_receptacle_noun'),(),CN+'charnier/nom','Mass grave/ossuary, not staking pole. TLFi explicitly traces it to Latin carnarium, the place or container for meat.'),
 13120:(3901369,(0,),('carn:fr:native-suffix:chemical:-ine','-ine'),(),CN+'carnitine','Chemical name: pinned article explicitly gives Latin carn- with chemical suffix -ine; the original muscle derivation is preserved in the provenance.'),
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
for n,(line,slots,(key,component),parents,publisher,reason) in spec.items():
 proof=export(line,slots)
 assert proof['lemma']==b.archive(n)['word']
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,base=13000 if key.startswith('pan:') else None)
b.write(sys.argv[3],len(spec))
