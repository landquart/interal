"""Reviewed exact recipient derivations for fac, judic, tend, cred, vac, nasc, ordin, pan."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
I_D=k('judic','latin-pivot:iudicium','-ium:denominal_act_or_office_noun',5700)
TE=k('tend','native-suffix:state:-enza','-enza:deverbal_disposition_noun')
CR=k('cred','latin-pivot:creditum-nominalization','creditum_nominalization',3181)
VAC=k('vac','latin-pivot:vacans','-nt-:lexicalized_present_participle')
OR=k('ordin','latin-pivot:ordino','-are:denominal_verb')
PA=k('pan','prefix:together:con','com-',13048)
spec={
1349:(8409,(0,),(),k('fac','latin-pivot:factus','-t-:lexicalized_participle'),('fatto','fare2'),'Exact adjective completed, not homomorphic substance use, noun fact/event, or merely inflection. Adjectival Latin factus from facere, lexicalized t-stem.'),
5701:(406513,(0,),(),I_D,('giudiziario','giudizio','https://logeion.org/iudiciarius'),'Exact judicial adjective for proceedings. Latin iudiciarius formed on brought-forward iudicium, older -ium on family judic before -arius; this scope belongs to judic, not the previously resolved dic family scope.'),
5703:(47861,(0,1),(),I_D,('pregiudizio','giudizio'),'Exact preconception/opinion without facts, while dictionary gives separately recognized legal harm. Classical praeiudicium from prae- plus already formed iudicium; prior -ium with respect to judic.'),
5705:(545544,(0,),(47861,),I_D,('pregiudizievole','pregiudizio','giudizio'),'Exact harmful adjective, through the harm-related sense of pregiudizio, not merely the prejudice sense. Both documented under same praeiudicium head; first -ium on judic.'),
11910:(55465,(0,),(),TE,('tendenza','tendere'),'Exact natural inclination, not the mathematical value. Native and Treccani derive from tendere; the Italian deverbal -enza precedes no other lexical formative.'),
11924:(462625,(0,),(55465,),TE,('tendenzioso','tendenza'),'Exact biased presentation with particular agenda. Treccani traces the tendency/position sense of already derived tendenza, earlier -enza, not the dative or bare lexical stem.'),
11926:(8825,(0,),(),k('tend','prefix:direction:ad','ad-',11921),('attento','attendere'),'Exact attentive adjective, not a homographic verb form of attentare. Latin attentus from attendere, itself ad- + tendere.'),
3183:(48285,(0,),(),CR,('accreditare','credito'),'Exact give credibility/credit, not diplomatic credentials. Direct Italian derivation from already lexicalized credito (Latin creditum), so original nominal participle precedes later a-.'),
3184:(54378,(0,),(),k('cred','latin-pivot:credibilis','-bilis',3179),('incredibile','credibile','https://logeion.org/incredibilis'),'Exact not credible. Latin in- added to already derived credibilis; prior capacity suffix -bilis on credere.'),
3188:(None,(),(48285,),CR,('accreditamento','accreditare','credito'),'Exact bank accounting credit action. The frozen definition is too narrow (professional recognition); Treccani explicitly documents banking sense and confirms derivation from accreditare. First lexicalized creditum remains evaluated.'),
12330:(337224,(0,),(),VAC,('vacante','vacare'),'Exact lexicalized adjective of unoccupied position, not a mere conjugation. Vacans from vacare with lexicalized -nt- first.'),
12331:(92792,(1,2),(),VAC,('vacanza','vacante','vacare'),'Exact official holiday or leave/pause, not mere vacant office. Treccani gives French vacance as intermediary of substantivized Latin vacantia/vacans; prior -nt- inherited in the formation.'),
12334:(134933,(0,),(),k('vac','prefix:out:ex','ex-',12335),('evacuare','evacuazione','https://logeion.org/evacuo'),'Exact leave/empty a place collectively, not another sense. Latin evacuare is prefix-led formation from the vacuous root, matching already established ex- model of exact Italian action noun; the semantic no-occupants reading is documented as part of the verb.'),
7986:(418189,(0,),(),k('nasc','latin-pivot:natalis','-alis:deverbal_adjective',7985),('natalita','natale1'),'Exact birth rate, not liturgical feast. From adjectival natale continuing Latin natalis, prior -alis.'),
7991:(2195,(0,),(),k('nasc','prefix:direction:in','in-'),('innato',),'Exact innate/from birth adjective. Latin innatus is from innasci, already adds in- to nasci; no later nominal -tio required.'),
7996:(None,(),(),k('nasc','latin-pivot:natura','-tura',7997),('naturalizzare','naturale','natura'),'Exact naturalise (original civic sense), not necessarily the biological reflexive. French naturaliser from naturel/naturalis, with earlier Latin natura on nasci; -tura survives the newer layers.'),
8529:(108187,(0,),(),OR,('subordinare','ordinare'),'Exact assign lower importance. Medieval Latin subordinare adds sub- to independently derived earlier ordinare from ordo; denominal verb formative precedes sub-.'),
8531:(406518,(0,),(),OR,('ordinazione','ordinare'),'Exact ordering/arrangement corresponding to core Ordenación reading, not only merchandise commission. Latin ordinatio follows already formed ordinare from ordo, first denominal -are.'),
8532:(52916,(0,),(),OR,('ordinanza','ordinare'),'Exact official ordinance or resolution, not the technical military homonym. Italian derivation from ordinare already contains Latin denominal verb formative before -anza.'),
13049:(None,(),(),PA,('https://dizionario.internazionale.it/parola/compagna','compagno1'),'Exact feminine companion noun, not the feminine adjective. This authorized archive ID remains separate for the scope but uses proven same compagno formational branch (historical bread-sharing), not an artificial new feminine model.'),
13053:(None,(),(),PA,('accompagnatore','accompagnare','compagno1'),'Exact female companion/escort professional in neutral scope, not the distinct euphemistic occupation sense. Accompagnatore/accompagnatrice inherit the compagno path from accompanying, before person suffix and grammatical gender.'),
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
