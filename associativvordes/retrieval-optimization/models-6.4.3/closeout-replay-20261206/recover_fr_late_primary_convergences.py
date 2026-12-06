"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
MT=C('ment','latin-pivot:mentalis','-alis',7037)
ME=C('merc','latin-pivot:mercor','mercari_denominative_verb_from_merx',7088)
spec={
7039:(2076870,(0,),MT,(),CN+'mentalisme','Exact linguistics approach to meaning, not illusionism. TLFi defines the same Bloomfieldian use and documents mental + -isme; French mental from Latin mentalis on mens. The related English influence has the same formative.'),
7040:(2076866,(0,),MT,(),CN+'mentalisme','Exact related to mentalism adjective, not a magician noun. TLFi documents the French -iste adjective on mental; Larousse confirms the exact mentalism relation. Both direct adjective and through mentalisme preserve the prior Latin mentalis.'),
7085:(403515,(0,),ME,(),AF+'A9M1758','Exact pertaining to commerce. French via Italian mercantile, Treccani documents mercante via mercatante, from mercatare on mercatus. ThLL VIII col.790 explicitly derives the market noun from mercari; first Latin mercari from merx matches the market model before the Italian adjective.'),
7092:(299834,(1,),ME,(403515,),AF+'A9M1759','Exact economic doctrine, not the separate eagerness-for-profit register. The Académie applies mercantile as source for the specialized economic sense as well; inherits same Latin mercari branch.'),
8834:(283399,(0,),C('pend','latin-pivot:penso','penso_iterative_verb',8840),(),TL+'compenser','Exact restore a lost balance. TLFi traces Latin compensare; Lewis–Short explicitly decompounds com-penso. The separately attested frequentative pensare of pendere precedes the addition of com-, like the same evidence in pensif.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr' and (j.get('etymology_texts') or line in (2076870,2076866,299834))
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j.get('etymology_texts')}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n != 7092:
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
