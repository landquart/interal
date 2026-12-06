"""Reviewed exact Italian ren, ped, carn memberships; documented derivation only."""
from recover import Batch, Path, source, I
import json,sys
IT='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
EN='5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291'
T='https://www.treccani.it/vocabolario/'
LEI='https://stampa.lei-digitale.it/pdf/LEI%20XII%20%28%2Acardeus%20-%20katl-%29.pdf'
def k(f,p,c,w=None): return f+':it:'+p,c,w
P=k('ped','latin-pivot:pedalis','-alis',317)
E=k('ped','prefix:out:ex','ex-')
R=k('ren','latin-pivot:renalis','-alis:classical_relational_adjective')
A=k('ren','prefix:adjacency:ad','ad-')
S=k('ren','prefix:above:sur','sur-')
L=k('carn','latin-pivot:carnalis','-alis:classical_relational_adjective')
V=k('carn','italian-pivot:carnelevare','levare:lexical_compound')
F=k('carn','latin-pivot:carnifex','facere:lexical_compound')
N=k('carn','latin-pivot:carnarium','-arium:classical_receptacle_noun')
B=k('carn','prefix:direction:in','in-')
spec={
12975:(None,None,E,(8811,),(T+'spedizione/',T+'spedire/'),'Expedition, not consignment. Treccani distinguishes the expedition sense from shipping; expedition derives from Latin expeditio, itself from expedire with ex- on pes/pedis.'),
12976:(None,2058694,E,(136618,8811),(T+'spedizioniere/',T+'spedizione/',T+'spedire/'),'Freight-forwarding agent, not customs broker. From spedizione in the shipping sense, from spedire and Latin expedire; ex- precedes all later suffixation.'),
311:((135215,(0,)),None,P,(139088,),(T+'pedalare/',T+'pedale3/',T+'pedale1/'),'Pressing the pedals, not the metaphorical verb. Pedalare derives from mechanical pedale (noun lexicalization of the continued Latin pedalis), so -alis is first.'),
312:((406285,(0,)),None,k('ped','french-pivot:pedicure','cura:lexical_compound'),(),(T+'pedicure/','https://www.cnrtl.fr/etymologie/p%C3%A9dicure'),'Person who treats feet; preserve the professional sense rather than the separate treatment noun. French pédicure explicitly combines Latin pes/pedis and cura/curare, with the same first lexical care component.'),
313:((627215,(0,)),None,k('ped','compound:pedi-metro','metro:lexical_compound'),(),(T+'pedometro/',),'Instrument measuring distance walked. The first new formative is the lexical measurement component -metro: no intermediate independent derivative.'),
318:(None,1336177,P,(135215,139088),(T+'pedalata/',T+'pedale3/','https://dizionario.internazionale.it/parola/pedalata'),'One pedal stroke, not figurative pedaling; De Mauro gives this sense and Treccani derives the noun from pedalare, itself from pedale with the earlier -alis.'),
319:((471077,(0,)),None,k('ped','latin-pivot:pedo','-ō:denominal_person_noun',314),(44259,),(T+'pedonale/',T+'pedone1/'),'Reserved for pedestrians, exact archived locution means space for pedestrians; Italian pedonale derives from pedone pedestrian, previously documented from Latin pedo, not in the chess/tree branch.'),
320:((419675,(0,)),None,P,(139088,),(T+'pedaliera/',T+'pedale3/'),'Machine part actuated with the feet, not specifically the aircraft or instrument sense. Pedaliera follows mechanical pedale, earlier -alis.'),
13224:((55761,(0,)),None,R,(136542,),(T+'renale/',),'Renal adjective. Explicit Late Latin renalis from ren; first -alis.'),
13225:(None,2090916,A,(136542,),(T+'adrenale/',),'Adrenal adjective, separately documented as ad- + rene by Treccani. The native-like reinterpretation ad- plus renale in the English extraction does not supersede the dictionary’s explicit derivation.'),
13226:((41256,(0,)),None,A,(136542,),(T+'adrenalina/',T+'adrenale/'),'The Italian noun is a loan of coined English adrenaline. Treccani identifies Latin ad- and ren in the coinage; -ina is not the first formation.'),
13227:((449671,(0,)),None,A,(41256,),(T+'adrenergico/',T+'adreno/',T+'adrenalina/'),'Exact adjective; Treccani identifies adren(alina) + ergico and independently Latin ad- + ren in the shared modern formative, preceding -ergico.'),
13228:(None,None,A,(),('https://www.sapere.it/enciclopedia/adrenocorticale/',T+'adreno/'),'Exact De Agostini adjective adrenocorticale, explicitly adreno- + corticale; Treccani’s adreno- documents earlier ad- + ren.'),
13229:((456364,(0,)),None,S,(211172,),(T+'surrenale/',T+'surrene/'),'Surrenal adjective follows noun surrene, which Treccani forms from sur- and rene.'),
13230:((211172,(0,)),None,S,(136542,),(T+'surrene/',),'Adrenal gland noun; early sur- + rene established by the direct article.'),
13231:(None,2070107,R,(55761,),(T+'renale/',),'Exact intrarenal adjective and explicit intra- + renale; -alis in the older documented renalis is chronologically first.'),
13232:(None,None,R,(55761,),('https://ssu.elearning.unipd.it/pluginfile.php/1265151/mod_folder/content/0/5.%20Lingue%20speciali.pdf?forcedownload=1#page=9','https://www.treccani.it/enciclopedia/anuria/',T+'renale/'),'The University of Padua’s exact Italian prerenale example is under spatial prefixation (as opposed to temporal pre-); Treccani attests it in anuria. The Italian base renale continues Latin renalis, hence -alis predates pre-.'),
13233:((420757,(0,)),None,k('ren','native-suffix:chemical:-ina','-ina:scientific_substance_noun'),(136542,),(T+'renina/',),'Exact Italian substance noun, explicitly rene + -ina, not through ad-/sur- variants.'),
13137:((421994,(0,)),None,L,(2054,),(T+'carnale/',),'Exact fleshly/bodily adjective, not the sibling’s consanguineous reading. Late Latin carnalis from caro/carnis with -alis.'),
13138:((141591,(0,)),None,L,(421994,),(T+'carnalita/',T+'carnale/'),'Corporeal sensuality, Lat. carnalitas from already formed carnalis; -alis first, not -itas.'),
13139:((94026,(0,)),None,L,(421994,),(T+'carnalmente/',T+'carnale/'),'Exact adverb in a sensual/fleshly way; later -mente follows the earlier -alis from carnalis.'),
13141:((948,(0,)),None,V,(),(T+'carnevale/','https://www.treccani.it/magazine/lingua_italiana/domande_e_risposte/lessico/lessico_833.html','https://iris.cnr.it/retrieve/21577f83-91b6-4abb-b57d-0ff7f2efc99d/prod_324017-doc_98122.pdf#page=326'),'Exact festival. Treccani and the historical TLIO attest the carne-levare lexical combination; the native record lists alternatives, but the distinct carrus navalis suggestion is not the established editor’s historical derivation.'),
13142:((458726,(0,)),None,V,(948,),(T+'carnevalesco/',T+'carnevale/'),'Exact carnival-related adjective, not figurative noisy or undignified. The documented first formation from carne is carne-levare, earlier than -esco.'),
13143:((114560,(0,)),None,F,(),(T+'carnefice/',),'Exact executioner. Treccani gives Latin carnifex = caro and facere; first facere component, not a later Italian inflection.'),
13144:((48971,(0,)),None,F,(114560,),(T+'carneficina/',T+'carnefice/'),'Exact massacre, Latin carnificina from already composed carnifex; facere is earlier than the noun suffix.'),
13145:((130643,(0,)),None,k('carn','latin-pivot:carnatio','-atio:denominal_result_noun'),(2054,),(LEI+'#page=116',T+'carnagione1/'),'Human complexion, not heraldry or limestone. LEI XII s.v. CARNATIO pp. 231–232 documents exact 14th-century carnagione and says the Late Latin word continues in it; Treccani generically derives exact sense from carne. Historical -atio in carnatio predates the Italian reflex -agione.'),
13146:(None,None,N,(),(T+'carnaio/',LEI+'#page=113'),'Place with many dead bodies. The Polysemy is explicit in Treccani and the same recipient head is directed from Latin carnarium; initial -arium precedes the new Italian sense.'),
13147:(None,None,N,(),(T+'carniere/',LEI+'#page=114','https://iris.cnr.it/retrieve/862f2893-f75c-46de-a538-b2b519d454a2/prod_197261-doc_42971.pdf#page=324'),'Hunter’s game bag, not the hunted game itself. LEI CARNARIUM attests the exact meaning and TLIO supplies the Occitan intermediate carnier; -arium remains first.'),
13148:((435456,(0,1)),None,B,(2054,),(T+'incarnare/',),'Embodiment verb across two closely related dictionary senses; Late Latin incarnare expressly in- with caro.'),
13149:((462869,(0,)),None,B,(435456,),(T+'incarnazione/',T+'incarnare/'),'Giving embodiment to a spiritual being; incarnatio follows the already documented in- verb incarnare.'),
13150:(None,1179170,B,(435456,),('https://id.accademiadellacrusca.org/articoli/che-colore--lincarnato/26028',T+'incarnato/',T+'incarnare/'),'Distinct noun complexion, not the homographic adjective, shown by recipient English-edition noun sense and directly by Crusca/Treccani. Lexicalized Latin participle/Italian incarnare shares first in-.'),
13151:(None,None,B,(435456,),(T+'reincarnare/',T+'incarnare/'),'Pronominal reincarnate, Treccani confirms spelling and exact usage; re- reapplies to the already derived in- verb incarnare.'),
13152:((138491,(0,)),None,B,(435456,),(T+'reincarnazione/',T+'reincarnare/'),'Belief in reincarnation, not person who re-enacts another’s deeds; Italian noun from reincarnare, with earlier in- before re-.'),
}
def exp(j,h,t,line,pin,slots=()):
 assert j['lang_code']=='it'
 p={'lemma':j['word'],'original_line':line,'source_edition_sha256':pin,'raw_sha256':h,'trimmed_raw_sha256':t,'source_pos':j['pos']}
 ety=j.get('etymology_texts',j.get('etymology_text'))
 if ety:p['stated_etymology']=ety
 if slots:
  s={i:j['senses'][i] for i in slots}
  assert all(r.get('glosses') and not (r.get('alt_of') or r.get('form_of')) for r in s.values())
  p['sense_slots']={i:r['glosses'] for i,r in s.items()}
 return p
raw=source(Path(sys.argv[2]),{a[0] for a,*_ in spec.values() if a}|{p for _,_,_,parents,_,_ in spec.values() for p in parents},IT)
eng=source(Path(sys.argv[3]),{e for _,e,*_ in spec.values() if e},EN)
b=Batch(Path(sys.argv[1]))
for n,(it,en,(key,component,witness),parents,urls,reason) in spec.items():
 d=b.archive(n)
 z=b.c.execute('select payload from intake_identity where id=?',(I(n),)).fetchone()
 loc=json.loads(z[0])['source_loci'] if z else []
 proof={'publisher':urls[0],'source_documents':list(urls),'reason':reason,'parent_articles':[exp(*raw[p],p,IT) for p in parents]}
 if it:proof['native_exact_recipient']=exp(*raw[it[0]],it[0],IT,it[1])
 if en:proof['english_exact_recipient']=exp(*eng[en],en,EN,(0,))
 if n in (311,312,313,319,320):assert d['gloss']==proof['native_exact_recipient']['sense_slots'][0][0]
 hits=[]
 for kind in ('native','english'):
  p=proof.get(kind+'_exact_recipient')
  if not p:continue
  assert p['lemma']==d['word']
  hits.extend(x for x in loc if isinstance(x,dict) and x.get('raw_sha256') in (p['raw_sha256'],p['trimmed_raw_sha256']) and x.get('slot') in p.get('sense_slots',{}) and x.get('pos')==p['source_pos'])
 if n in (12976,13137,13138,13139,13142,13143,13144,13145,13148,13149,13150,13152,13224,13225,13226,13229,13230,13231,13233):assert hits,n
 if loc:proof['pinned_intake_loci']=hits or loc
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[4],len(spec))
