"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
spec={
10736:(320585,(0,),C('simil','latin-pivot:fac-simile','fac:lexical_compound'),(),AF+'A9F0046','Exact archival hyphenated fac-similé, a separate authorized spelling lexeme. Both spellings share one model; Académie directly records the exact head, copy sense and fac simile expression, resolving the pinned explicit orthographic pointer without treating it as a different dictionary sense. Relative to simil-, the added lexical partner is fac.'),
12316:(50201,(0,),C('vac','latin-pivot:vacuus','-uus:lexical_adjective'),(),AF+'A9V0026','Exact state of emptiness, not narrow Buddhist concept. Lewis–Short explicitly lists vacuus on vaco (https://cld.bbaw.de/lemma/lat/vacuus) and Georges gives vacuitas on vacuus (https://logeion.org/vacuitas); -uus is earlier than the abstract -itas.'),
3432:(459618,(0,),C('da','latin-pivot:data','-t-:lexicalized_participle',3427),(),TL+'dater','Exact lexically dated/outmoded adjective, not a pure inflection token. Dater from date per TLFi, date in turn from lexicalized written Latin data in the opening formula date/dated, earlier than lexical adjectival specialization.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values()}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=None):
 j,h,t=raw[line]
 assert j['lang_code']=='fr' and (j.get('etymology_texts') or line in (320585,459618))
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos'],'stated_etymology':j.get('etymology_texts')}
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not r.get('form_of') and (not r.get('alt_of') or (line==320585 and r['alt_of']==[{'word':'facsimilé'}])) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,component,witness),parents,publisher,reason) in spec.items():
 proof=export(line,slots);d=b.archive(n);assert proof['lemma']==d['word']
 if n != 10736:
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
