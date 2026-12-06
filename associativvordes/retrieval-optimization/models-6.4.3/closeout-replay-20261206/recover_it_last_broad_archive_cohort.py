"""Reviewed exact Italian recipient formations after prior waves."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
LU=k('lumin','technical-suffix:state:-escenz','-escenz',6726)
ME=k('memor','latin-pivot:memoro','memorare_denominative_verb_from_memor')
spec={
2520:(450287,(0,),(),k('ced','prefix:away:de','de-'),('predecessore','https://logeion.org/decessor','https://www.alatius.com/ls/index.php?l=decessero'),'Exact person previously occupying a post. Treccani analyzes praedecessor from already lexical decessor, and Latin dictionaries document decessor from de- plus cedere; prae- comes later.'),
2708:(538629,(0,),(),k('civ','historical-fr-suffix:quality:-isme','-isme',2699),('civismo',),'Exact civic-mindedness; Treccani explicitly gives French civisme from Latin civis, not civilis. French -isme gives the same historical pivot independently verified for Spanish.'),
2765:(61721,(0,),(),k('clam','prefix:direction:ad','ad-'),('acclamare',),'Exact acclaim with shouts. Italian acclamare directly continues Latin ad- plus clamare with assimilation.'),
2767:(24974,(0,),(),k('clam','prefix:out:ex','ex-'),('esclamare',),'Exact to exclaim aloud, not archaic to complain. From Latin ex- plus clamare.'),
3966:(112367,(0,),(),k('err','prefix:away:ab','ab-'),('aberrazione','aberrare'),'Exact departure from the norm, not astronomy, genetics or optics. Latin aberratio continues already prefixed aberrare.'),
5231:(536984,(0,),(),k('grat','latin-pivot:gratulor','gratulari_deadjectival_verb_from_gratus',5194),('congratulare','https://alatius.com/ls/index.php?id=19921'),'Exact literary manifestation of joy. Earlier Latin gratulari is already an independent derived verb from gratus before it takes con-.'),
5284:(47111,(0,),(),k('habit','latin-pivot:habituo','-uare',5247),('abituare',),'Exact to make someone accustomed. From Latin habituare based on habitus in the established habit family, not directly the Latin inhabit/dwell branch.'),
6753:(139929,(0,),(),LU,('luminescenza','https://onlinelibrary.wiley.com/doi/10.1002/andp.18882700703'),'Exact scientific light emission other than by raising temperature. Recipient names lumen; documentary historical source is Wiedemann’s 1888 Luminescenz, a technical formation -escenz later adapted in Italian.'),
6756:(419005,(0,), (139929,),LU,('luminescente','luminescenza','https://onlinelibrary.wiley.com/doi/10.1002/andp.18882700703'),'Exact giving off luminescence. Treccani explicitly derives adjective from luminescenza. Its earlier technical -escenz is preserved, rather than treating the apparent adjectival ending as independently attached to lumen.'),
93:(None,(),(406284,),k('manu','compound:manu-cure','cura:lexical_compound',108),('manicure','https://www.cnrtl.fr/etymologie/manucure'),'Exact process of nail and hand care in publisher sense 2, not the native extract’s exclusively practitioner sense. Both documented branches share donor French compound, first cura relative to manus.'),
6978:(40011,(0,),(),ME,('commemorare','https://logeion.uchicago.edu/memorando'),'Exact solemn commemorating; originally con- attached to the already derived verb memorare (< memor), as shown by native comparative evidence and Latin dictionary.'),
6980:(7828,(0,),(40011,),ME,('commemorazione','commemorare','https://logeion.uchicago.edu/memorando'),'Exact act of commemorating. Latin commemoratio follows commemorare and its earlier denominative verb memorare, not a direct nominal addition to memor.'),
167:(72738,(0,),(),k('ocul','prefix:one:mono','mono-',156),('monocolo',),'Exact one-eyed adjective, not a lens or telescope noun. Latin monoculus adds Greek mono- to Latin oculus.'),
170:(404334,(0,),(),k('ocul','native-suffix:iste:agent','-ista'),('oculista',),'Exact doctor specializing in diseases of the eye, not adjectival use. Italian medical noun with -ista attached to Latin oculus stem.'),
8622:(None,(),(614895,),k('pat','latin-pivot:passivus','-ivus'),('passivita','passivo'),'Exact general passivity, not accounting liabilities. Publisher supplies the sense of its empty native gloss and derives from passivo, continuing already derived Latin passivus.'),
8858:(134183,(0,),(),k('pend','native-suffix:lexicalized_participle:-ente','-ente:lexicalized_present_participle'),('pendente',),'Exact hanging/dangling adjective as a lexical publisher headword. Italian present participle of pendere used adjectivally, not jewelry or slope noun and not an inflected token.'),
9584:(49365,(1,),(),k('pugn','prefix:against:in','in-'),('impugnare2',),'Exact historical “wage war” sense, which publisher independently attests in impugnare², not the unrelated homograph impugnare¹ holding in one’s fist. Latin in- precedes pugnare.'),
9751:(517306,(0,),(),k('quis','prefix:back:re','re-'),('requisizione','https://logeion.uchicago.edu/requiro'),'Exact compulsory requisition by civil or military authority. Requisitio uses already prefixed requirere, from re- plus quaerere.'),
10003:(137967,(0,2),(),k('reg','prefix:di','di-'),('diretto','dirigere'),'Exact direct adjective in motion or figurative directness, not verb token or boxing noun. Its recognized Latin parent directus is a form of dirigere, preserving earlier di-; no separate participle-first model.'),
10050:(615292,(0,),(),k('rid','latin-pivot:ridiculus','ridiculus_deverbal_adjective'),('ridicolizzare','ridicolo'),'Exact to make ridiculous. Italian from ridicolo on French pattern but preserves the same earlier Latin deverbative adjective ridiculus.'),
10241:(549953,(0,),(),k('san','latin-pivot:sanare','-are:denominal_verb',10216),('sanatorio','sanare'),'Exact hospital institution for chronic care. Italian noun modeled on English but continues already derived sanatorius from Latin sanare (< sanus), first -are.'), 
10444:(75073,(0,),(),k('sec','native-suffix:lexicalized_participle:-ante','-ante:lexicalized_present_participle'),('secante','secare'),'Exact adjective that cuts/intersects, not the nominal trigonometric function. Italian -ante participle of secare lexicalized in cutting/intersecting sense.'),
11339:(450736,(0,),(),k('struct','prefix:together:con','con-'),('costruttore','costruire'),'Exact adjective that constructs, not person noun homograph. Latin constructor builds on already prefixed construere.'),
11816:(117615,(0,),(),k('ten','latin-pivot:tenax','-ax'),('tenacia','https://logeion.uchicago.edu/tenax','tenace'),'Exact quality of being tenacious. Latin tenacia/tenacitas is based on the tenax stem tenac-, already -ax on tenere.'),
1072:(51551,(0,),(),k('ven','prefix:direction:in','in-'),('invenzione','https://logeion.uchicago.edu/invenio'),'Exact innovative creation or invention. Latin inventio from already prefixed invenire, in- plus venire before nominalization.'),
12537:(24341,(0,),(),k('vert','latin-pivot:verso','-āre:frequentative',12520),('versatile','versare1'),'Exact human versatile across occupations. From Latin versatilis from already derived frequentative versare on vertere, earlier than adjectival -tilis.'),
12733:(None,(),(),k('voc','latin-pivot:uocalis','-alis',12667),('https://dizionario.internazionale.it/parola/vocalista','https://dizionario.internazionale.it/parola/vocalist','https://www.sapere.it/dizionario/italiano/vocalista/','vocale'),'Exact music vocalist, attested adapted Italian vocalista. De Mauro and Sapere identify borrowing of English vocalist from vocal, for which the exact English model already proves earlier Latin vocalis -alis.'),
12746:(None,(),(),k('voc','prefix:out:ex','ex-'),('evocatore','evocare','https://logeion.uchicago.edu/evoco'),'Exact common agent and adjective for evoking, including evocation of spirits; no embryological sense mapped. Earlier ex- already in Latin evocare, following documented voc family in other exact Italian recipients.'),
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
