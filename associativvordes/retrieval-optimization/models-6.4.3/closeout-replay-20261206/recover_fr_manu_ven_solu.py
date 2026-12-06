"""French manu/ven/solu review; keep conflicting etymologies unassigned."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
M=('manu:fr:latin-pivot:manipulus','-pulus:classical_handful_formation',None)
S=('solu:fr:native-suffix:deverbal:-able','-able',None)
spec={
 61:(299145,(0,2),M,(),CN+'manipuler','Physical handling via French manipule or Latin manipulare; the pharmacy article and Latin alternative both continue manipulus, formed on manus.'),
 64:(234897,(0,),('manu:fr:latin-pivot:manu_factura','factura:lexical_compound',None),(),CN+'manufacture','Manufacturing activity sense, not the building or staff. First mano/manu + factura lexical compound.'),
 66:(299231,(0,),('manu:fr:latin-pivot:manuteneo','tenere:lexical_compound',60),(),CN+'manutention','Warehouse cargo handling, via Medieval Latin manutentio/manutenere; first compound of manu plus tenere.'),
 68:(299132,(0,),M,(299145,),CN+'manipulation','Action of physical handling. Manipuler has prior manipulus formation before French -ation.'),
 69:(299125,(0,),M,(299145,),CN+'manipulateur','Exact adjective denoting one who handles. Alternative Latin manipulator route shares manipulus prior to the agent formative.'),
 70:(64003,(0,),('manu:fr:latin-pivot:manualis','-alis',63),(),CN+'manuellement','Manually, adverb of manuel. Historic manualis with -alis precedes -ment.'),
 71:(1004744,(0,),('manu:fr:compound:manu-cure','cura:lexical_compound',62),(),CN+'manucure','Do a manicure or care for hands. The lexical verb derives from the exact base manucure, already manu + cura.'),
 74:(233442,(0,),('manu:fr:latin-pivot:manuteneo','tenere:lexical_compound',60),(),CN+'maintenance','Action of keeping equipment in good condition. The documented maintenir route, including the English reborrowing where applicable, already has manu plus tenere.'),
 75:(288607,(0,),('manu:fr:latin-pivot:manceps','capio:lexical_compound',76),(),CN+'émanciper','Liberate, from emancipare, via the legal mancipare/manceps formation with manus plus capere. Ex- is later.'),
 1031:(274324,(0,),('ven:fr:prefix:direction:ad','ad-',None),(),AF+'A9A3397','Exact sudden adventure slot. Adventura comes from the future participle of advenire; ad- precedes future-participle formation.'),
 1032:(69708,(4,5),('ven:fr:prefix:together:con','con-',1033),(),CN+'convenir','Agree or make an agreement, via Latin convenire, with con- first on venire.'),
 1038:(312477,(0,),('ven:fr:prefix:above:sur','sur-',None),(),AF+'A9S3739','Exact coming suddenly slot. Académie identifies French sur- and venir; not the distinct Latin subvenire route behind souvenir and subvenir.'),
 1041:(306451,(0,),('ven:fr:prefix:forward:pro','pro-',None),(),AF+'A9P4812','Exact originate/derive slot. Académie gives pro- + venire in Latin provenire.'),
 1042:(14529,(0,1,2),('ven:fr:prefix:through:per','per-',None),(),AF+'A9P0800','Reach a limit/goal or arrive; Latin pervenire independently derives from per- plus venire.'),
 1047:(39362,(0,1),('ven:fr:prefix:under:sub','sub-',None),(39361,),AF+'A9S2477','Memory/recollection noun from substantivized souvenir; the verb continues Latin subvenire, so the first prefix is sub-.'),
 10842:(311336,(0,),S,(),AF+'A9S2044','Exact able-to-pay slot. A learned derivation with -able from solvere; distinct from the Latin solubilis physical sense.'),
 10850:(384607,(0,),('solu:fr:prefix:separation:ab','ab-',10854),(),CN+'absolu','Exact complete/without restriction slot. Absolutus is a participle of absolvere; ab- is earlier than the adjectivization.'),
 10853:(296454,(0,),S,(311336,),AF+'A9I1483','Exact state of an insolvent debtor. Two Académie articles give insolvabilité from insolvable from solvable, so first -able precedes in- and -ité.'),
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
 proof=export(line,slots);d=b.archive(n)
 assert proof['lemma']==d['word']
 if n in (1031,1038,1041,10842,10850,10853):assert d['gloss'] in proof['sense_slots'][slots[0]]
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
