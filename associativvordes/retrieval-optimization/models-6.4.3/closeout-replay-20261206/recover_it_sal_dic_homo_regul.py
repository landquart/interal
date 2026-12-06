"""Reviewed exact Italian sal, dic, homo and regul derivations; admissions unchanged."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
S=k('sal','latin-pivot:salinus','-inus:denominal_adjective')
A=k('sal','native-suffix:denominal-verb:-are','-are:denominal_verb')
R=k('regul','latin-pivot:regulare','-are:denominal_verb')
X=k('regul','latin-pivot:regularis','-aris',238)
G=k('homo','greek-pivot:homogenes','genos:lexical_compound')
L=k('homo','greek-pivot:homologos','logos:lexical_compound')
H=k('homo','compound:sexual','sexual:lexical_compound')
J=k('dic','latin-pivot:iudex','ius:lexical_compound',3744)
spec={
10164:(None,(),(),S,('salino',),'Exact adjective containing salt, not the conjugated verb or the technical potassium-residue noun. Treccani gives salinus from Latin sal; first -inus.'),
10165:(80919,(0,),(),S,('salinita','salino'),'Exact salt concentration, from salino; Latin salinus already has -inus before later abstract -ità.'),
10166:(50267,(0,),(),A,('salare',),'Exact to add salt rather than regional skipping of school; Treccani explicitly derives it from sale, not Latin salire. First Italian -are.'),
10167:(7879,(0,),(),k('sal','prefix:direction:in','in-'),('insalata','insalare'),'Exact dish of raw vegetables. Insalata follows insalare, independently derived by Treccani from sale with in-, not from already derived salare.'),
10169:(41929,(0,),(),k('sal','italian-pivot:salame','-me:denominal_noun'),('salame','https://salamedifelino.museidelcibo.it/per-saperne-di-piu/focus-su/il-salume-chiamato-salame-un-parmigianismo-dellitaliano/'),'Exact sausage, not the insult. Medieval salamen/sallamine is identified by the historical dialectologist, with the original -amen explicit and attestation of the pork product; canonical cross-language salame-model spelling -me.'),
10171:(54052,(0,),(),k('sal','latin-pivot:salmuria','muria:lexical_compound'),('salamoia',),'Exact brine preserving food or industrial goods. Late Latin compound sal + muria is explicitly documented.'),
10172:(544605,(0,),(),k('sal','prefix:removal:dis','dis-'),('dissalare',),'Exact remove dissolved salt from a substance, not merely washing food. Treccani explicitly derives dissalare directly from sale plus dis-, not from salare.'),
10173:(None,(),(),S,('desalinizzazione','desalinizzare','salino'),'Exact desalination. Treccani documents desalinizzazione from desalinizzare and the verb from salino, so Latin salinus -inus is first.'),
10174:(55838,(0,),(50267,),A,('salato','salare'),'Exact lexicalized adjective containing salt, not noun taste or pure participle. It follows already formed salare so first -are.'),
10175:(None,(),(50267,),A,('salatura','salare'),'Exact act of salting, from verb salare; prior -are survives -tura.'),
237:(53688,(0,),(),R,('regolamento','regolare2'),'Exact set of rules, not a homographic verb form or the settlement senses. Regolamento from regulating verb regolare, whose Late Latin regulare was formed from regula.'),
239:(53692,(0,),(),R,('regolazione','regolare2'),'Exact setting rules to govern an activity, not specifically the second genomic sense. First Late Latin verbal -are on regula.'),
240:(465992,(0,),(),R,('regolatore','regolare2'),'Exact adjective regulating, not the noun for a device. Native and Treccani derivations both go through regulare rather than through regularis.'),
241:(141090,(0,), (53688,),R,('regolamentare1','regolamento','regolare2'),'Exact prescribed by regulations, not the unrelated, homographic verbal sense. Adjective from regolamento, ultimately regulating verb with earlier Late Latin -are.'),
242:(157897,(0,), (53688,),R,('regolamentazione','regolamentare2','regolamento','regolare2'),'Exact preparation/establishment of a regulation. The regulating verb’s earlier -are precedes its derivative regolamento and the second regulating verb.'),
243:(None,(),(),X,('regolarita','regolare1'),'Exact regularity. Adjectival regolare proceeds from regularis, with lexical -aris already present before -ità.'),
244:(None,(),(),X,('irregolarita','irregolare','regolare1'),'Exact irregularity. The Italian adjective continues irregularis built on regularis; compare late Latin irregularitas with the same earlier -aris.'),
245:(455919,(0,),(),X,('regolare1','https://dizionario.internazionale.it/parola/regolarmente'),'Exact adverb in a regular manner, not verbal regolare. Treccani lists adverb under the adjective and De Mauro segments regular[e] + -mente, with older -aris.'),
3735:(56343,(0,1),(),k('dic','latin-pivot:vere-dictum','vere:lexical_compound'),('verdetto2','https://dizionario.internazionale.it/parola/verdetto'),'Exact verdict noun, not the adjective greenish. Both editors explicitly date the phrase medieval Latin vere dictum before the Old French and English intermediary, so first independent semantic component with dic is vere.'),
3743:(16886,(0,1),(),J,('giudicare','giudice'),'Exact verb to judge, from Latin iudicare < iudex; the latter’s ius component is first.'),
3747:(None,(),(16886,),J,('aggiudicare','giudicare','giudice'),'Exact assign/award by a deciding body (including by auction); Latin adiudicare is ad- plus already derived iudicare; ius precedes ad-. Native extraction lacks a definition, so exact entry comes from Treccani.'),
3750:(406355,(0,),(),k('dic','latin-pivot:dictio','dictio_deverbal_action_noun',3730),('giurisdizionale','giurisdizione'),'Exact juridictional adjective. Treccani documents immediate ancestor iurisdictio as iuris + already derived dictio, a deverbal action noun of dicere. Same earlier element as confirmed giurisdizione model, not iudex.'),
5417:(60851,(0,),(),G,('omogeneo',),'Exact same kind/nature adjective, broadly and not just an applied technical sense. Greek homogenēs has the generative genos component before subsequent formations.'),
5418:(461866,(0,),(60851,),G,('omogeneita','omogeneo'),'Exact unity and uniformity noun, not separately defined scientific sense. Scholastic Latin homogeneitas follows homogeneus and earlier Greek homo-gen(ēs).'),
5419:(462643,(0,),(60851,),G,('omogeneizzare','omogeneo'),'Exact make homogeneous; newly formed -izzare on omogeneo follows earlier genos component.'),
5420:(38605,(0,),(),L,('omologo',),'Exact corresponding/similar adjective, not a gene or chromosome-specific reference. Ancient Greek homólogos formed homo- with logos.'),
5421:(423094,(0,),(38605,),L,('omologia','omologo'),'Exact logical/general correspondence. Greek homologia derived from already formed homologos, so first logos.'),
5424:(235,(0,),(),k('homo','compound:zygote','zygote:lexical_compound'),('omozigote',),'Exact adjective homozygous. Treccani explicitly separates omo- + zigote.'),
5425:(40820,(1,),(),H,('omosessuale','https://www.treccani.it/magazine/lingua_italiana/articoli/parole/omocodia.html'),'Exact adjectival orientation reading, not the homographic person noun. Modern hybrid omo- plus the independent sexual component; same first formation under the earlier German parallel regardless of immediate transmission.'),
5426:(52854,(0,),(40820,),H,('omosessualita','omosessuale'),'Exact same-sex attraction noun. The older omo- + sexual compound precedes later -ità.'),
5427:(None,(),(462643,60851),G,('omogeneizzazione','omogeneizzare','omogeneo'),'Exact homogenization, directly documented by Treccani. Derives via omogeneizzare from omogeneo with the Greek compound genos first.'),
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
 if n in (10165,10167,10171,10172,10174,5417,5418,5419,5420,5421,5424,5425,5426):assert d['gloss']==p['sense_slots'][slots[0]][0]
 z=b.c.execute('select payload from intake_identity where id=?',(I(n),)).fetchone()
 if z:
  loc=json.loads(z[0])['source_loci']
  hits=[x for x in loc if isinstance(x,dict) and x.get('raw_sha256') in (p.get('raw_sha256'),p.get('trimmed_raw_sha256')) and x.get('slot') in slots and x.get('pos')==p.get('source_pos')]
  p['pinned_intake_loci']=hits or loc
 p.update(parent_articles=[export(x) for x in parents],publisher=e[0],source_documents=e,reason=reason)
 b.use(n,key,component,p,witness=witness)
b.write(sys.argv[3],len(spec))
