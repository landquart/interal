"""Attested French formations with frozen exact reading slots."""
from recover import Batch, Path, source
import sys
PIN='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
CN='https://www.cnrtl.fr/definition/'
AF='https://www.dictionnaire-academie.fr/article/'
def C(el):return ('inter:fr:native-compound:'+el,el+':lexical_compound',None)
def P(key,form,w=None):return ('pon:fr:prefix:'+key,form,w)
def T(key,form,w=None):return ('ten:fr:prefix:'+key,form,w)
V=('fac:fr:latin-pivot:verifico','veri-:lexical_compound',None)
I=('inter:fr:native-compound:act','act:lexical_compound',None); PN=P('together:con','con-',9168);TN=T('together:con','con-',11779)
spec={
 1259:(13512,(0,),('fac:fr:latin-pivot:factum-nominalization','factum_nominalization',1258),(),AF+'A9F0061','Factuel is an adaptation of English factual from fact; Lat. factum lexical nominalization precedes adjectival suffix -al.'),
 1272:(236407,(0,),('fac:fr:latin-pivot:gratifico','grati-:lexical_compound',None),(),AF+'A9G1296','Gift or reward; borrowed from gratificatio, from gratificari, first gratus plus facere.'),
 1280:(311111,(0,),('fac:fr:latin-pivot:significo','signi-:lexical_compound',1281),(),CN+'signification','Meaning/significance, not legal service of notice; Latin significatio from significare. Earlier compound retained.'),
 1283:(315223,(0,),V,(),CN+'vérification','Exact event of checking. Verificatio and French vérifier share the earlier Latin verificare made from verus and facere.'),
 1285:(315218,(0,1),V,(315223,),CN+'vérificateur','A checker, not unrelated derivatives: regardless of verifier vs verification as the immediate base, the earlier verificare compound is already documented.'),
 380:(426067,(0,2),I,(),CN+'interaction','Reciprocal action. Recipient inter- + action is preserved, but the explicit Nov. 29 methodology example groups interaction and interactive under the first act element, not separate evidence.'),
 381:(61852,(0,),C('continental'),(),CN+'intercontinental','Exact archived reading between two continents; source independently documents inter- + continental.'),
 388:(296578,(0,),C('stellaire'),(),CN+'interstellaire','Exact among-the-physical-stars reading; first lexical companion stellaire, not a homonymous entertainment use.'),
 391:(55932,(0,),I,(),CN+'interactif','Interactive adjective: source inter- + actif. The explicit methodology example groups this branch with interaction under the first act element.'),
 392:(1077216,(0,),I,(55932,),CN+'interactivité','Exact interactivity capability; source explicitly derives the noun from interactif, already inter- + actif.'),
 395:(2379066,(0,),C('personnel'),(),CN+'interpersonnel','Exact between-persons slot, independently attested compound with personnel.'),
 396:(1053493,(1,),C('connecter'),(),CN+'interconnecter','Exact reciprocal connection slot; source explicit connecter + inter-.'),
 9166:(45032,(0,),PN,(283641,),CN+'composant','Exact component of a more complex whole. Composer borrowed Latin componere with French remodeling, earliest con-.'),
 9167:(283641,(0,2,3,5),PN,(),CN+'composer','Compose or put together, material or artistic; earlier Latin componere predates the remodeling after poser.'),
 9169:(286613,(2,),P('away:de','de-'),(),AF+'A9D1558','Depose from office, not mechanical removal. Académie separates the old deponere borrowing reinforced by poser from a later mechanical derivative.'),
 9170:(290746,(0,),P('out:ex','ex-',9171),(),AF+'A9E3486','Exact make visible/known slot; Latin exponere first ex- with remodeling after poser in French.'),
 9172:(295475,(0,),P('upon:in','in-'),(),CN+'imposer','Exact place upon; borrowed from imponere, assimilated in- before ponere.'),
 9175:(306277,(0,2,5),P('forward:pro','pro-',9176),(),AF+'A9P4633','Put forward or suggest. Original pro- + ponere retained through later replacement with poser morphology.'),
 9181:(302261,(0,),P('against:ob','ob-',9173),(),CN+'opposant','Exact legal opponent adjective already is opposer, through Latin opponere with ob-.'),
 11780:(11564,(0,),TN,(),AF+'A9C3823','Interior contents, lexical noun from the participle of contenir; earlier Latin continere has con-.'),
 11784:(286948,(1,2),T('away:de','de-',11783),(),CN+'détention','Legal detention. The linked détenir source is already documented from Latin detinere; later nominal formation does not replace de-.'),
 11785:(311595,(0,),T('under:sub','sub-'),(),AF+'A9S2465','Exact hold/support slot. Latin sustinere with first sub- + tenere and inherited assimilated variant.'),
 11789:(532330,(0,),TN,(),AF+'A9C3814','Exact freight-container slot. Native term coined from contenir and compared with English container, not solely based on resemblance.'),
 11794:(299231,(0,),('ten:fr:latin-pivot:manuteneo','manu-:lexical_compound',11793),(),CN+'manutention','Exact handling/moving goods slot. Medieval manutentio or manutenere preserves earlier manu with tenere.'),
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
 if n in (381,388,392,395,396,1259,1272,1283,9166,9170,9172,9181,11780,11785,11789,11794):
  assert d['gloss'] in proof['sense_slots'][slots[0]]
 proof.update(parent_articles=[export(p) for p in parents],publisher=publisher,reason=reason)
 b.use(n,key,component,proof,witness=witness)
b.write(sys.argv[3],len(spec))
