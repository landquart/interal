"""Reviewed exact recipient derivations for ferr, fin, scrib, hetero, aud and mov."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
A=k('fin','prefix:direction:ad','ad-')
U=k('aud','latin-pivot:auditor','-tor',716)
M=k('mov','latin-pivot:motivus','-ivus',801)
H=k('hetero','compound:sexual','sexual:lexical_compound')
spec={
4138:(138281,(0,),(),k('ferr','native-suffix:quality:-oso','-oso'),'ferroso','General containing-iron adjective is the fixed gloss; do not limit this token to Fe(II). The Italian head is explicitly ferro + -oso.'),
4139:(138280,(0,),(),k('ferr','native-suffix:chemical:-ico','-ico:scientific_relational_adjective'),'ferrico','Exact adjective referring to trivalent iron; derivation from ferro directly with -ico.'),
4140:(None,(),(),k('ferr','technical-suffix:substance:-ite','-ite'),'ferrite','Exact metallurgy Fe-alpha solid solution in carbon steels, not the separate ceramic or mineral senses. Treccani’s exact head sense 1 is chemically named from ferro with -ite.'),
4142:(415419,(0,),(),k('ferr','compound:magnetic','magnetico:lexical_compound'),'ferromagnetico','Exact adjective ferromagnetic: compound of ferro- and magnetico. The publisher bridges the overly narrow lay gloss without carrying over the source definition.'),
4143:(417547,(0,),(),k('ferr','latin-pivot:ferratus','-atus:denominal_adjective'),('ferritina','https://pmc.ncbi.nlm.nih.gov/articles/PMC4771812/','https://www.merriam-webster.com/dictionary/ferritin','https://cld.bbaw.de/lemma/lat/ferratus'),'Exact protein ferritin. Recipient Treccani gives ferro as ultimate source; cross-language name documented as Latin ferratus or earlier Ferratin on the same Latin adjective, followed by technical -in/-ina. Both histories preserve earlier -atus, not the steel ferrite model.'),
4258:(1480,(0,),(),k('fin','latin-pivot:finio','-ire:denominal_verb',4259),'finire','Exact bring to completion, not the second killing sense. Latin finire explicitly derived from finis.'),
4262:(49985,(0,),(),k('fin','prefix:limit:de','de-',4261),('definizione','definire'),'Exact defining/describing lexical meaning. Latin definitio from already prefixed definire; de- first, before -tio.'),
4263:(442260,(1,),(),A,('raffinare','https://dizionario.internazionale.it/parola/raffinare','https://www.sapere.it/sapere/dizionari/dizionari/Italiano/R/RA/raffinare.html','https://tlio.ovi.cnr.it/voci/001336.htm'),'Exact technical refining of a substance. De Mauro and De Agostini explicitly make raffinare an ra- derivative of affinare; TLIO documents the earlier affinare on fine/fino in the purification sense. Earliest aff- (assimilated ad-), not added secondary ra-.'),
4264:(135863,(0,),(),k('fin','prefix:together:con','con-'),('confinare','confine'),'Exact bordering sense; from confine < Latin confine/confinis “sharing a boundary”, with earlier con- on finis. The unrelated transitive gloss is not transferred.'),
4267:(None,(),(442260,),A,('raffinamento','raffinare','https://dizionario.internazionale.it/parola/raffinare','https://tlio.ovi.cnr.it/voci/001336.htm'),'Exact processing noun refining attested in Treccani synonyms entry historical technical use. Already derived raffinare follows affinare, preserving first aff- (ad-) before ra- and -mento.'),
533:(406713,(0,),(),k('scrib','latin-pivot:manuscriptus','manu-:lexical_compound'),'manoscritto','Exact adjective written by hand, not the homographic noun for document. Latin manu scriptus composes the independent hand element with scriptus; manuscript historical model registered in EN/FR/ES.'),
538:(54802,(0,),(),k('scrib','latin-pivot:scriptus','-t-:lexicalized_participle'),'scritto','Exact lexical adjective written (communicated in writing), not the separate literary work noun or merely grammatical record. Latin scriptus adjective is the lexicalized t-stem from scribere.'),
541:(540268,(0,),(),k('scrib','prefix:across:trans','trans-',536),'trascrivere','Exact writing out a fair copy. Latin transcribere directly adds trans- to scribere.'),
542:(None,(),(),k('scrib','prefix:under:sub','sub-'),'sottoscrivere','Exact writing down/beneath a writing, closely tied to signing in modern usage. Treccani gives the older literal definition and explicit Italian sotto- + scrivere on Latin sub-scribere.'),
543:(None,(),(),k('scrib','prefix:before:prae','prae-',534),('prescritto','prescrivere'),'Exact prescribed/stipulated adjective, not a medical-only or expiration reading and not solely an unanalysed participle. Treccani’s lexical adjective follows already prefixed Latin prae- + scribere before participial formation.'),
5356:(423045,(0,),(),k('hetero','greek-pivot:heterogenes','genos:lexical_compound',5355),('eterogeneita','eterogeneo'),'Exact heterogeneity/difference of characteristics. Native etymology and Treccani lead through eterogeneo, with earlier Greek genos component.'),
5360:(119961,(0,),(),k('hetero','compound:zygote','zygote:lexical_compound'),'eterozigote','Exact heterozygous adjective, not homographic noun for an organism. Compounded from Greek-derived etero- and zigote.'),
5361:(463272,(0,),(),k('hetero','compound:troph','troph:lexical_compound'),'eterotrofo','Exact heterotrophic adjective; Treccani and exact extraction give etero- plus Greek-derived troph non-affix lexical component.'),
5362:(42014,(1,),(),H,'eterosessuale','Exact orientation adjective, not noun person. Italian compound etero- + sessuale; earlier foreign compound variants have the same first distinct component.'),
5363:(50443,(0,),(42014,),H,('eterosessualita','eterosessuale'),'Exact heterosexuality, from already formed eterosessuale. Later noun -ità does not constitute a distinct initial formative.'),
708:(65144,(0,),(),k('aud','compound:logia','logia:lexical_compound'),'audiologia','Exact health discipline studying hearing impairments, explicitly audio- plus lexical -logia; audio- is the stem of audire in the technical compound.'),
709:(71121,(0,),(),k('aud','compound:metry','metria:lexical_compound'),'audiometria','Exact hearing-measurement noun, from audio- plus lexical Greek-derived -metria.'),
713:(463477,(0,),(),k('aud','latin-pivot:audibilis','-bilis:deverbal_capacity_adjective'),('inudibile','udibile','udire2'),'Exact inaudible, from in- + lexically derived udibile. Treccani identifies Late Latin audibilis from audire; -bilis precedes the negative prefix.'),
714:(None,(),(),U,('https://dizionario.internazionale.it/parola/auditor','https://www.merriam-webster.com/dictionary/auditor','https://logeion.org/auditor'),'Exact finance professional matches De Mauro’s entry. Merriam-Webster directly connects this exact finance reading through Anglo-French to Medieval Latin auditor, with the original -tor agent suffix, not a new suffix on English audit.'),
715:(421672,(0,),(),U,('auditorio2','https://logeion.org/auditorium','https://cld.bbaw.de/lemma/lat/auditorius'),'Exact auditorium hall noun, not adjectival hearing sense and not audience meaning. Gaffiot explicitly derives Latin auditorium in hall scope from auditor, with alternate adjectival mediation in Lewis & Short still built on auditor. Earlier -tor as in confirmed uditorio, without changing judgments in other languages.'),
793:(450776,(1,2),(),M,('motivare','motivo'),'Exact to motivate, not limited to giving a legal justification. From motivo then Latin motivus with earlier -ivus.'),
797:(43145,(0,),(),k('mov','native-suffix:action:-mento','-mento:deverbal_action_noun'),('movimento','muovere'),'Exact ordinary displacement/movement, not a social movement or inflected movimentare. Italian -mento from muovere.'),
799:(139758,(0,),(),k('mov','latin-pivot:mobilis','mobilis_adjective_from_movere',792),('mobilitare','mobile1'),'Exact mobilize in the military reading. From Latin mobilitare, ultimately the older mobilis; the lexical adjectival formative precedes the verb suffix.'),
800:(410537,(0,),(450776,),M,('motivazione','motivare','motivo'),'Exact motive leading to a particular action, not formal judgment justifications. From motivare on motivo < motivus, prior -ivus.'),
802:(8612,(0,),(),k('mov','prefix:out:e','e-'),('emozione_res-6b5bee4d-001a-11de-9d89-0016357eee51','https://www.cnrtl.fr/etymologie/%C3%A9mouvoir'),'Exact emotion as felt state. French émotion follows émouvoir, which continues Latin emovere = e- + movere. Later -tion modeled on the noun motion does not change the first formative.'),
}
spec={n:(ln,slots,parents,kx,(urls,) if isinstance(urls,str) else urls,reason) for n,(ln,slots,parents,kx,urls,reason) in spec.items()}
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
