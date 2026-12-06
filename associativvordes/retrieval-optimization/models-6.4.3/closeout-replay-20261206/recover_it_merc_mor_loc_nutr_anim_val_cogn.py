"""Reviewed exact recipient derivations for merc, mor, loc, nutr, anim, val and cogn."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
C=k('merc','prefix:together:con','con-',7106)
M=k('mor','prefix:direction:ad','ad-')
N=k('nutr','latin-pivot:nutritio','-tio',8382)
A=k('anim','native-suffix:practice_or_doctrine:-isme','-isme')
V=k('val','native-pivot:valuta','-ut-:lexicalized_participle')
spec={
7103:(52511,(0,),(),k('merc','latin-pivot:mercor','mercari_denominative_verb_from_merx',7108),('mercante','mercatante','mercatare','mercato'),'Exact merchant; Treccani traces the contraction of mercatante, earlier Italian mercatare, and mercato from Latin mercatus/mercari, with mercari first new lexeme from merx. Same documented root model as mercato.'),
7107:(132958,(0,),(),C,('commerciale','commercio'),'Exact commerce-related adjective, not the profit-only or TV senses. Latin commercialis or recipient derivation on commercio both go through commercium con- + merx; con- precedes -alis.'),
7110:(451967,(0,),(132958,),C,('commercializzare','commerciale','commercio'),'Exact commercialize; from already derived commerciale and Latin commercium, first con-.'),
7111:(145246,(0,),(451967,132958),C,('commercializzazione','commercializzare','commerciale','commercio'),'Exact making saleable, commercialization. Later -izzazione follows commercializzare; first con- in commercium.'),
944:(74918,(1,),(),M,('ammortizzare','https://dizionario.internazionale.it/parola/ammortizzare','https://accademiadellacrusca.it/it/consulenza/la-moltiplicazione-dei-verbi-in-em-izzareem/1055'),'Exact absorb/dampen suspension oscillations, not the expense meaning. De Mauro directly supports assimilated ad- plus root-bearing old morto and -izzare, and Crusca corroborates the parallel older family with a-. Prefix-led parasynthetic model; inflective participle of morire is not counted as another lexical derivative.'),
950:(51014,(0,),(),k('mor','prefix:negative:im','im-',945),('immortalita','immortale'),'Exact immortality as never dying, not heraldic or lasting notoriety senses. Latin immortalitas follows already formed immortalis; classify with the existing historical im- model.'),
951:(7899,(0,),(),M,('ammortamento','ammortare','https://dizionario.internazionale.it/parola/ammortare'),'Exact amortization in accounting. From ammortare, expressly old morto plus assimilated ad- and verbal -are; earlier prefix-led formation before -mento.'),
952:(102806,(0,),(),k('mor','latin-pivot:mortifico','-fic-:lexical_compound'),('mortificare',),'Exact figurative humiliation or moral hurt, with documented earlier Late Latin “put to death” formation mors and facere. Same lexical compound as other control languages.'),
6173:(108230,(0,),(),k('loc','prefix:direction:ad','ad-'),('allocazione','allocare'),'Exact allocation across spending uses; Treccani explicitly documents a(d)- on locare in this Italian formation modeled on English allocate. Historical root model matches the earlier verified allocation in other control languages.'),
6174:(448199,(0,2),(),k('loc','latin-pivot:loco','-ō:denominal_verb',6172),('dislocare','locare'),'Exact distribute across places, not necessarily the military or relocation senses. Treccani specifically directs dis- to the already derived Latin locare, preserving earlier denominal formative in line with EN dislocate.'),
6175:(138470,(0,),(),k('loc','french-pivot:locomotif','motivus:lexical_compound'),('locomotiva',),'Exact locomotive vehicle. Historical French locomotive lexicalized from locomotif with Latin loco, grammatically ablative of locus, plus motivus. The lexical addition with respect to loc is motivus.'),
6178:(106435,(0,),(),k('loc','native-suffix:grammatical:-ativus','-ativus'),('locativo1',),'Exact grammatical locative; Treccani explicitly derives it directly from locus on the model of other case names. Do not mix with locativo2 “concerning renting” based on locare.'),
8383:(455841,(0,),(),k('nutr','latin-pivot:nutriens','-nt-:lexicalized_present_participle'),('nutriente','nutrire'),'Exact nourishing adjective, not bare participle or separate technical nutrient noun. From nutrire by lexicalized -nt- participial formative.'),
8386:(None,(),(),N,('malnutrizione','nutrizione'),'Exact malnutrition, including imbalanced nutrition. Treccani expressly derives from mala and already formed nutrizione, with historical -tio before added mal-.'),
8387:(55437,(0,),(),N,('nutrizionale','nutrizione'),'Exact nutrition-related adjective from nutrizione; prior Latin nutritio -tio.'),
8389:(50045,(0,),(),N,('denutrizione','nutrizione','https://www.cnrtl.fr/etymologie/d%C3%A9nutrition'),'Exact undernutrition/wasting caused by insufficient nutrition. French dénutrition adds dé- to nutrition, which already continues Latin nutritio.'),
1828:(2377,(0,),(),k('anim','latin-pivot:animalis','-alis:classical_relational_adjective'),('animale',),'Exact animal noun, not the adjective or a rough person. Latin animal as nominalized neuter of animalis, derived from anima with -alis before conversion.'),
1837:(39770,(0,),(),A,('animismo',),'Exact Tylorian religious anthropological sense, not separate Stahl medical theory. The Latin anima root takes the learned -ism component; recipient primary dictionary supplies distinction including the anthropological sense.'),
1838:(114345,(0,),(39770,),A,('animista','animismo'),'Exact adherent of animism, not metallurgy worker. Treccani explicitly links this reading to animismo; the earlier -ism precedes specialized -ista.'),
12405:(135644,(0,),(),k('val','latin-pivot:aequivaleo','aequus:lexical_compound'),('equivalente','equivalere'),'Exact equal in validity or value, not noun equivalent in chemistry or mere conjugation. Earlier Latin aequus with valere as a lexical compound.'),
12408:(8377,(0,),(),V,('valutare','valuta'),'Exact estimate price/value. Italian valutare follows valuta, itself lexicalized from old valuto participle of valere, distinct from -or in valore.'),
12409:(8315,(0,),(8377,),V,('valutazione','valutare','valuta'),'Exact determination of value, not medical or pedagogical special sense. Prior lexicalized valuto/valuta formative remains first.'),
2890:(31223,(2,),(),k('cogn','latin-pivot:cognoscentia','-entia:deverbal_action_or_state_noun'),('conoscenza','conoscere'),'Exact abstract knowledge/knowing, not acquaintance person. Late Latin cognoscentia follows cognoscere; noun-forming -entia is the first independent component in this branch.'),
2892:(420702,(0,),(),k('cogn','latin-pivot:cognitiuus','-ivus'),('cognitivo','cognito'),'Exact cognitive adjective. Treccani’s Latin cognitus is the grammatical participial base, not the independent action noun cognitio. In the exact language the first lexical -ivus follows this participle.'),
2896:(None,(),(),k('cogn','latin-pivot:cognitio','-tio',2891),('https://studiareconmetodo.unimib.it/dallo-studio-alle-strategie/imparare-a-imparare/la-metacognizione/','https://rivistedigitali.erickson.it/corpo-societa-educazione/archivio/vol-1-n-2/il-metodo-magritte/','cognizione'),'Exact metacognition, reflection on cognition. Italian academic sources directly segment meta- and cognitio; first -tio in earlier Latin cognitiō, before meta-.'),
}
raw=source(Path(sys.argv[2]),{ln for ln,*_ in spec.values() if ln}|{p for _,_,parents,_,_,_ in spec.values() for p in parents},PIN)
def export(line,slots=()):
 j,h,t=raw[line]
 assert j['lang_code']=='it'
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos']}
 if j.get('etymology_texts') and not any('mancante' in v for v in j['etymology_texts']):p['stated_etymology']=j['etymology_texts']
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
b=Batch(Path(sys.argv[1]))
for n,(ln,slots,parents,(key,component,witness),urls,reason) in spec.items():
 d=b.archive(n)
 e=[v if v.startswith('https') else T+v+'/' for v in urls]
 p=export(ln,slots) if ln else {}
 if ln:assert p['lemma']==d['word']
 z=b.c.execute('select payload from intake_identity where id=?',(I(n),)).fetchone()
 if z:
  loc=json.loads(z[0])['source_loci']
  hits=[x for x in loc if isinstance(x,dict) and x.get('raw_sha256') in (p.get('raw_sha256'),p.get('trimmed_raw_sha256')) and x.get('slot') in slots and x.get('pos')==p.get('source_pos')]
  p['pinned_intake_loci']=hits or loc
 p.update(parent_articles=[export(x) for x in parents],publisher=e[0],source_documents=e,reason=reason)
 b.use(n,key,component,p,witness=witness)
b.write(sys.argv[3],len(spec))
