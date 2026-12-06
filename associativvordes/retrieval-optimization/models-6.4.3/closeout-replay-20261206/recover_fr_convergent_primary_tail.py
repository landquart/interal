"""French frozen-reading closures across independently documented family branches."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(f,p,c,w=None):return (f+':fr:'+p,c,w)
TL='https://www.cnrtl.fr/etymologie/'
spec={
10786:(334483,(0,),C('sol','prefix:away:de','de-'),(),TL+'désoler','Exact deserted or ravaged adjective in the archival grouping. Classical desolare/desolatus from de- plus solus as documented by TLFi. Spiritual consolation sense influence is recorded separately, not used as a model for this reading.'),
13119:(62534,(1,),C('carn','native-suffix:learned_adjective:-é','-é'),(),AF+'A9C0863','Exact containing meat. Académie explicitly documents learned French formation on Latin caro, carnis; the French adjective differs from inherited charnu and from carnage.'),
1593:(258854,(0,),C('ag','latin-pivot:agens','agens:lexicalized_agent',1592),(),TL+'agence','Exact occupation/action of an agent. TLFi states French agent or Italian agenzia from agente; both share the lexicalized Latin agens. This model does not resolve immediate donor priority.'),
6733:(692432,(0,),C('lumin','technical-suffix:state:-escence','-escence:technical_state_noun'),(),AF+'A9L1343','Exact nonthermal light emission. Académie identifies a learned formation on lumen and TLFi specifies the analogy with phosphorescence; Wiedemann Annalen 1888 p.447 gives parallel scientific coinage Luminescenz (doi:10.1002/andp.18882700703). This is not a claim that the French adjective descends from this noun.'),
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
 if n not in (13119,):
  assert d['gloss'] in proof['sense_slots'][slots[0]], n
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
