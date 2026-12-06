"""Reviewed exact recipient derivations for hered, tribu, ment, archa, fund, numer, cre, corp and pac."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
D=k('tribu','prefix:separation:dis','dis-',12282)
M=k('ment','latin-pivot:mentalis','-alis',7051)
F=k('fund','latin-pivot:fundamentum','-mentum',4635)
P=k('cre','prefix:forward:pro','pro-')
PC=k('pac','latin-pivot:pacificus','-fic-:lexical_compound',8573)
spec={
12284:(None,(),(),D,('ridistribuzione','distribuzione','distribuire','https://dizionario.internazionale.it/parola/redistribuzione'),'Exact internal alias redistribuzione for ridistribuzione. Frozen entry is a spelling alias; independent publisher and the recipient main entry provide exact sense and formation through prior dis- + tribuere.'),
12285:(445996,(0,),(),D,('distributore','distribuire','https://logeion.org/distributor'),'Exact person who distributes, not the machine. Late Latin distributor agent from distribuere, whose dis- on tribuere was first.'),
12286:(None,(),(),k('tribu','prefix:direction:ad','ad-',12277),('attributivo','attribuire','attributo'),'Exact grammatical attributive adjective; Treccani’s two close parent references attribuire and attributo both resolve to Latin attribuere with earlier ad-.'),
5315:(None,(),(),k('hered','latin-pivot:hereditas','-itas',5311),('ereditiera','eredita'),'Exact woman who receives or is expected to receive a large inheritance. Treccani explicitly derives the recipient noun from eredità, French héritière is the analogy, not a directional alternative from Latin hereditare. Prior -itas in hereditas.'),
7053:(None,(),(),M,('mentalismo','mentale1'),'Exact philosophy/psychology term rather than stage performance. From mentale1, Late Latin mentalis with denominal -alis.'),
7054:(None,(),(),M,('mentalista','mentalismo','mentale1'),'Exact adherent of mentalism. Derived from mentalismo on Late Latin mentalis, with earlier -alis, not the new -ista.'),
7057:(406559,(0,),(),k('ment','prefix:away:de','de-',7056),('demente',),'Exact adjective in dementia meaning, not figurative foolish. Latin demens already combines de- and mens.'),
1942:(78179,(1,),(),k('archa','greek-pivot:archaikos','-ikos:relational_adjective'),('arcaico',),'Exact primordial/early-stage adjective; archaikos derived from archaios with earlier productive -ikos.'),
1947:(None,(),(),k('archa','scientific-pivot:archaeopteryx','pteryx:lexical_compound'),('archeopterige','https://grandidizionari.hoepli.it/Dizionario_Italiano/parola/a/archeotterige.aspx?query=archeotterige'),'Exact spelling archeotterige attested by Hoepli as variant of archeopterige, scientific Archaeopteryx. The independent Greek pteryx wing component is documented by Treccani.'),
1948:(None,(),(),k('archa','greek-pivot:archaiologia','-log-:lexical_compound',1945),('archeologo','archeologia'),'Exact female archaeologist, explicitly supplied by Treccani gender -a not a distinct formation. Byzantine archaiologos first adds the log- element; preserve exact authorized female scope.'),
3065:(117614,(0,1),(),k('corp','latin-pivot:corporo','-are:denominal_verb'),('corporazione','corporativo','https://logeion.org/corporo'),'Exact trade corporation or guild. Italian word from Latin corporatio, formed within the denominal corporare path from corpus; Latin verb counted first before -tio, not an English surface cut.'),
3066:(422056,(0,),(),k('corp','prefix:direction:in','in-',3069),('incorporare',),'Exact incorporate one material into another. Treccani explicitly treats Latin incorporare as a direct prefix-led formation from corpus, no implication from surface -are alone.'),
3070:(102775,(0,),(),k('corp','prefix:against:anti','anti-'),('anticorpo',),'Exact antibody noun. Italian anti- plus corpo according to recipient dictionary, historically German Antikörper supplies the same two independent elements.'),
3124:(86982,(0,),(),k('cre','prefix:back:re','re-',3128),('ricreare',),'Exact create again, not recreation in leisure sense. Latin recreare contains original re- with creare.'),
3125:(49870,(0,),(),P,('procreare',),'Exact bring forth offspring; Treccani and source give Latin direct pro- and creare.'),
3126:(53370,(0,),(49870,),P,('procreazione','procreare'),'Exact action of procreating. Latin procreatio follows earlier prefixed procreare.'),
4637:(50647,(1,),(),F,('fondamento','fondamentale'),'Exact substantive foundational assumption, not the structural foundation gloss used elsewhere. Latin fundamentum with -mentum is the earlier lexical formative; same approved Italian model relative to fund.'),
4638:(140763,(0,),(),F,('fondamentalismo','fondamentale','fondamento','https://www.merriam-webster.com/dictionary/fundamentalism'),'Exact general fundamentalism noun, extending the religious term. English word from fundamental; earlier Latin fundamentum before its derivative adjectival/further movement suffixes.'),
4639:(None,(),(140763,),F,('fondamentalista','fondamentalismo','fondamento','https://www.merriam-webster.com/dictionary/fundamentalist'),'Exact fundamentalist, religion-political doctrine. English/Italian derivation from the already formed fundamental/fondamentalismo cluster has earlier -mentum on fund.'),
8340:(55430,(0,),(),k('numer','native-suffix:relational:-ico','-ico:denominal_relational_adjective'),('numerico',),'Exact number-related adjective; directly from numero with -ico, not the unrelated figurative digital use alone.'),
8344:(417162,(0,),(),k('numer','latin-pivot:numĕro','-are:denominal_verb'),('numeratore','numerare'),'Exact numerator of a fraction, not an automatic numbering instrument. Latin numerare/Italian numerare is the already derived first verbal branch from numerus before the agent formative.'),
8345:(None,(),(),k('numer','native-compound:logia','logia:lexical_compound'),('numerologia',),'Exact study of mystical attributes ascribed to numbers; Italian dictionary explicitly compounds numero + -logia.'),
8574:(122617,(0,),(),PC,('pacifismo','pacifico1','https://www.cnrtl.fr/etymologie/pacifisme'),'Exact pacifism, opposition to war for settling disputes. Through French pacifisme/pacifique to Latin pacificus, earlier facere component.'),
8576:(415204,(0,),(),PC,('pacifista','pacifico1','https://www.cnrtl.fr/etymologie/pacifiste'),'Exact peace-loving adjective, separately from the demonstrator noun in the extract. French pacifiste/pacifique continue the prior Latin facere compound before later -iste.'),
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
