"""Reviewed French exact readings, seven family cohorts."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
SD=C('sign','prefix:limit:de','de-')
SB=C('simil','latin-pivot:similare','-are:denominal_verb')
TC=C('tribu','prefix:together:con','con-')
TD=C('tribu','prefix:apart:dis','dis-',12258)
RC=C('curr','prefix:repetition:re','re-',3288)
DG=C('da','latin-pivot:donum','donum_deverbal_gift_noun',3422)
DT=C('da','latin-pivot:data','-t-:lexicalized_participle',3427)
FD=C('fin','prefix:limit:de','de-',4240)
QR=C('quis','prefix:back:re','re-',None)
spec={
10662:(16904,(0,),SD,(),CN+'désigner','Exact to identify with markings or words; Latin designare first adds de- on signare/signum in this family.'),
10663:(286861,(0,1),SD,(16904,),CN+'désignation','Designation/appointment. The Latin designatio and French désigner lines converge on earlier designare with de-.'),
10668:(311075,(0,),C('sign','late-latin-pivot:signale','-al',10657),(),CN+'signalisation','Exact information signaling reading, from signaliser built on signal, earlier Latin signale.'),
10733:(310768,(0,),SB,(),CN+'semblable','Similar adjective from sembler, Late Latin similare from similis; earliest lexical verbal formation precedes -able.'),
10734:(309030,(0,),SB,(),CN+'ressembler','Exact resemble reading. Earlier sembl- in sembler from similare; added re- is later than the verbal formation.'),
12253:(274043,(0,),C('tribu','prefix:direction:ad','ad-',12254),(),CN+'attribuer','Exact confer an office, advantage or prerogative; Latin attribuere with ad-.'),
12255:(4325,(0,),TC,(),CN+'contribuer','Exact contribute to/succeed in a project. Latin contribuere earlier con-.'),
12256:(60058,(0,3),TC,(4325,),CN+'contribution','Contribution/share, via contributio from contribuere, first con-.'),
12257:(11615,(0,),TD,(),CN+'distribuer','Exact distribute among people or places; Latin distribuere first dis-.'),
12261:(50836,(0,),TD,(11615,),CN+'distributeur','Exact person who distributes, not the machine slot. Late Latin distributor keeps earlier distribuere with dis-.'),
12263:(349067,(0,),TC,(4325,60058),CN+'contributeur','Exact financial contributor. French contribuer/contribution or English contributor borrowing preserves shared Latin contribuere with con-.'),
3279:(9008,(2,),C('curr','native-pivot:courant','-ant:lexicalized_present_participle'),(),CN+'courant','Exact current or present adjective, not a conjugational participle slot; independently lexicalized from courir.'),
3283:(308011,(0,),RC,(),CN+'recours','Exact aid/assistance appeal. Recursus goes back to recurrere, the documented re- branch.'),
3284:(308055,(0,),RC,(),CN+'récurrence','Exact return to earlier state. Via récurrent and Latin recurrens from recurrere; first re- predates -ence.'),
3286:(303184,(0,),C('curr','prefix:through:per','per-'),(),CN+'parcourir','Exact traverse reading; named adaptation of percurrere or French par- + courir, both support the per-/par- component.'),
3290:(287376,(0,),C('curr','prefix:apart:dis','dis-'),(),CN+'discours','Exact concretely expressed speech reading, not only a technical specialization. Latin discursus is in the dis- discurrere branch.'),
3425:(287671,(0,),DG,(),CN+'donateur','Exact adjectival donor use. Latin donator from donare, already through the earlier lexical donum.'),
3426:(57881,(0,),DG,(),CN+'donnée','Exact lexical data item noun, from donner (not the verbal form); existing donner derives from earlier Latin donum.'),
3428:(285665,(0,),DT,(),CN+'dater','Exact assign a date; deriving French from date, earlier Latin data lexicalized participle. No link to the unrelated English date verb.'),
3430:(290783,(0,),C('da','prefix:across:trans','trans-',3429),(),CN+'extradition','Exact extradition from extrader with remodeled learned traditio. The relevant traditio/tradere branch already carries trans-; earlier precise French scope only.'),
3431:(601135,(0,),DT,(285665,),AF+'A9D0114','Exact scientific dating. Datation from dater, which is on date, the earlier lexicalized data.'),
3433:(287719,(0,),DG,(),CN+'donneur','Exact person giving, later -eur from donner, which has earlier Latin donum.'),
4234:(3189,(0,),FD,(),AF+'A9D0802','Exact define precisely. Latin definire in existing de- limit branch; do not extend to divergent Old French spelling or distinct sense.'),
4235:(57586,(0,),FD,(3189,),CN+'définition','Exact definition formulation. Definitio derives from definire and retains earlier de-.'),
4237:(283783,(0,),C('fin','prefix:together:con','con-'),(),AF+'A9C3512','Exact border-on sense. Old French from confins; Académie attests Latin confinia, already con- with fines.'),
9725:(289371,(0,),C('quis','prefix:direction:in','in-',9731),(),CN+'enquête','Exact methodical inquiry. Inquesta/inquisita is the participial stage of inquirere, already earlier in-.'),
9726:(308878,(0,1,2,3,4),QR,(),CN+'requérir','Demand/require; via requirere or native re- + quérir; model shared with proven requête owner alias, no new admission.'),
9728:(308916,(0,),QR,(308878,),CN+'réquisition','Exact action of requiring. Latin requisitio in same requirere line with earlier re-.'),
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
 if n not in (10663,10731,10733,10735,12255,12256,3279,9726): assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
