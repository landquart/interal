"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
spec={
10229:(310078,(0,),C('san','latin-pivot:sano','-ā:denominal_verb'),(),TL+'sanatorium','Exact specialized health establishment. French via English learned Latin sanatorium, TLFi explicitly formed on sanare. Lewis–Short at CLD s.v. sano gives the immediate Latin adjective sanus, so earliest lexical verb formation is -ā-; the institution word is later.'),
13007:(258435,(0,),C('pan','prefix:together:con','com-',13006),(),TL+'accompagner','Exact person accompanying. TLFi attests the derivative verb with a- on compain, attested Late Latin companio formed with cum and panis. First com- remains before the later participial/professional suffix.'),
6960:(299836,(1,),C('memor','latin-pivot:memoria','-ia',6958),(),TL+'mémorial','Exact concrete memorial monument. TLFi explicitly passes through memoriale, substantivized neuter of memorialis; Lewis–Short s.v. memorialis explicitly gives memoria as earlier base.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr' and (j.get('etymology_texts') or line==258435)
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j.get('etymology_texts')}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n!=13007:
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
