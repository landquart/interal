"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
spec={
12505:(308701,(0,1),C('vert','prefix:direction:in','in-',12509),(),TL+'renverser','Exact physical invert. TLFi traces re- plus Old French enverser, earlier envers in the Latin inversus or corresponding en- reversal branch; later re- does not replace the first in-/en-.'),
12513:(45024,(0,1,2),C('vert','latin-pivot:anniversarius','annus:lexical_compound'),(),TL+'anniversaire','Exact annually recurrent anniversary. TLFi identifies annus + versus in Latin anniversarius; relative to vert-, annual annus is the compound partner, with versus here as verbal participle.'),
4236:(384150,(2,),C('fin','prefix:direction:ad','ad-'),(),TL+'raffiner','Exact refining crude oil or natural gas. TLFi links the refining verb to affiner; exact parent affiner has a- plus fin, earlier than secondary re-.'),
4242:(307240,(0,),C('fin','prefix:direction:ad','ad-'),(384150,),TL+'raffinement','Exact subtlety/fineness. Later nominalization of raffiner in its documented figurative refinements; earlier affiner prefix is unchanged from the established root.'),
8511:(531902,(0,),C('ordin','prefix:together:con','con-',8506),(),TL+'coordinateur','Exact person coordinating work. Contrary to the pinned extraction’s etymology note pointing to modern ordinateur, TLFi traces the role noun to coordonner; the alternative adjectival/anatomical agent route uses coordination. Earliest co-/con- supported by both.'),
9979:(536937,(0,),C('reg','prefix:di','di-'),(),TL+'directive','Exact institutional guideline, not computing directive. TLFi known French directif and German military Direktive antecedent: both inherit direct- from Latin dirigere/its supine. First di- is the existing reg model, not -ive or the feminine lexicalization.'),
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
 if n not in (12513,8511):
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
