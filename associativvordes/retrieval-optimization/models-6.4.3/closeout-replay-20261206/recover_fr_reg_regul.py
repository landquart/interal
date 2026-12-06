"""Frozen French registry batch for reg and regul; no scope is re-admitted."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
ROIS='https://www.academie-francaise.fr/rois'
R=('reg:fr:latin-pivot:regio','-io:classical_action_or_result_noun',None,None)
N=('reg:fr:latin-pivot:regens','-nt-:lexicalized_present_participle',None,None)
V=('regul:fr:latin-pivot:regulare','-are:denominal_verb',None,210)
A=('regul:fr:latin-pivot:regularis','-aris',214,210)
F=('regul:fr:native-suffix:denominal-verb:-er','-er',None,210)
D=('reg:fr:prefix:di','di-',9975,None)
spec={
 12939:(1356,(0,1,3),R,(),ROIS,'Territorial region; borrowed from regio, documented deverbal of regere, not the organic region separately.'),
 12940:(308259,(0,),R,(1356,),CN+'régional','Regional; Latin regionalis transparently derives from regio, whose first deverbal noun formation precedes -alis.'),
 12941:(5056,(0,1),('reg:fr:latin-pivot:regalis','-alis:classical_relational_adjective',None,None),(),AF+'A9R1291','Sovereign prerogatives; learned derivative of regalis, not of regalia or of the modern French word royal.'),
 12942:(308301,(0,1),N,(308318,),AF+'A9R1301','State regency/office; Académie directly derives it from régent, inherited from the earlier lexicalized Latin participle regens.'),
 12943:(308318,(0,),N,(),AF+'A9R1307','Person exercising sovereign functions on another’s behalf; nominal borrowing from regens, present participle of regere.'),
 12944:(239605,(6,11),('reg:fr:latin-pivot:regimen','-men:classical_deverbal_noun',None,None),(),ROIS,'Political or institutional regime; from regimen, documented deverbal of regere. Not the fruit cluster of unrelated origin.'),
 12945:(308239,(0,),('reg:fr:latin-pivot:regimentum','-mentum:classical_deverbal_noun',None,None),(),ROIS,'Military regiment; borrowed from regimentum of regere, distinct documented pivot from regimen.'),
 212:(308319,(0,1,2),F,(308296,),AF+'A9R1342','Draw ruled lines or arrange in proper order. The exact modern article derives it from règle, prior to later action nouns.'),
 213:(57891,(0,2,3),V,(57893,308296),AF+'A9R1374','Regulation of a process; not the modern jurisprudential Anglicism. The recipient action noun follows réguler, from the Latin denominal verb regulare.'),
 215:(57893,(0,),V,(308296,),AF+'A9R1376','Adjust/control to a stable state; learned borrowing of regulare, which the Académie explicitly derives from regula.'),
 216:(57887,(0,),V,(57893,308296),AF+'A9R1373','Regulating adjective; direct learned use of regulare or the route via réguler both retain the same first Latin denominal verb.'),
 217:(308292,(0,),F,(308319,308296),CN+'réglage','Physical adjustment comes from régler + -age; specific modern sense follows the French denominal régler, which pre-exists the noun.'),
 220:(308312,(0,),A,(57894,308296),AF+'A9R1372','Conformity to established rules. The names regularitas and régularité share the first -aris of the documented regularis pivot.'),
 221:(296896,(0,),A,(308312,57894,308296),AF+'A9R1372','Nonconformity to rules: either irregularitas from irregularis, or irrégulier/régularité; all attest the earlier regularis branch.'),
 222:(64343,(0,1,2),A,(57894,308296),AF+'A9R1378','Regularly/systematically. The adverb inherits the earlier -aris; productive French -ment is later.'),
 9971:(308036,(0,),('reg:fr:latin-pivot:rectangulus','angulus:lexical_compound',9970,None),(),CN+'rectangulaire','Exact archived right-angle reading; first compound in rectangle retained before later -aire.'),
 9976:(289839,(0,),('reg:fr:prefix:ex','ex-',None,None),(),CN+'érection','Erection of a monument, exact archived slot. Latin erectio from erigere, earlier ex-/e- with regere.'),
 9978:(11218,(0,),D,(),CN+'directeur','Exact head/director reading. Borrowing from Latin director, agent noun of dirigere; the earlier di- is already documented by direction.'),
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
for n,(line,slots,(key,component,witness,base),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n)
 assert proof['lemma']==d['word']
 if n>=9900 and n<9999: assert d['gloss'] in proof['sense_slots'][slots[0]]
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness,base=base)
b.write(sys.argv[3],len(spec))
