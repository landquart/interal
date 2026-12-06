"""Reviewed exact Italian serial and recipient formations."""
from recover import Batch, Path, source, I
import json,sys
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
T='https://www.treccani.it/vocabolario/'
def k(f,p,c,w=None):return f+':it:'+p,c,w
LIB=k('liber','latin-pivot:libertas','-tas',6050)
ME=k('mer','latin-pivot:mensura','-ura:deverbal_action_noun',7010)
FR=k('frag','latin-pivot:fragmentum','fragmentum_deverbal_result_noun_from_frango',4531)
DI=k('dign','prefix:negative:in','in-',3800)
CI=k('cert','prefix:negative:in','in-')
spec={
10103:(18051,(0,1),(),k('rup','latin-pivot:ruptura','-tura',10102),('rottura',),'Exact break/rupture in physical and relational uses. Treccani corrects the native raptus typo to ruptus, participle of rumpere; Latin rupture noun is earlier than inheritance into Italian.'),
10107:(1606,(0,1,2,3),(),k('rup','prefix:intensive:con','con-',10106),('corruzione','corrompere'),'Historical corruptio derives from the exact corrumpere branch with earlier con-, not a new suffix directly on rumpere.'),
10205:(140505,(2,),(),k('salv','native-suffix:quality:-ezza','-ezza:denominal_abstract_noun'),('salvezza','salvo1'),'Exact rescue/safety after danger; -ezza directly on salvo, independent of the salvare branch.'),
10206:(457038,(2,),(),k('salv','latin-pivot:salvare','-are'),('salvataggio','https://www.cnrtl.fr/etymologie/sauvetage','https://www.cnrtl.fr/etymologie/sauver','salvare'),'Exact saving/help/rescue. Treccani and original donor source document sauvetage from sauver; the modified -etage is later than Latin salvus to salvare.'),
11738:(32500,(0,),(),k('tempor','latin-pivot:contemporaneus','con-',11729),('contemporaneo','https://www.ahdictionary.com/word/search.html?q=contemporaneous'),'Exact coeval adjectival reading. Recipient and comparative sources analyze the Late Latin via con- and tempus, with adjectival extension; this aligns with independently established Spanish Latin pivot and differs from modern temporary.'),
11739:(57853,(0,),(),k('tempor','latin-pivot:temporaneus','-aneus',11736),('temporaneo',),'Exact temporary/provisionally adverb; Treccani prints the adverb under temporaneo. Earlier Latin -aneus on tempus precedes -mente.'),
12461:(None,(),(),k('ver','latin-pivot:verifico','verificare_compound_on_verus',12457),('verificatore','verificare'),'Publisher exact professional verifier noun, distinct from other historic local uses. From verificare, already a compound of verus and facere.'),
12463:(56343,(0,),(),k('ver','anglo-french-pivot:verdit','dit:lexical_compound',12424),('verdetto2','https://www.merriam-webster.com/dictionary/verdict'),'Exact former Corte d’Assise ruling, not verdetto describing a green color. Donor English verdict continues Old French veirdit, including earlier spoken-decision element dit relative to ver.'),
2574:(51178,(0,),(),CI,('incerto',),'Exact indecisive person adjective. Italian incerto descends from Latin incertus, negative in- with certus.'),
2575:(51177,(0,),(51178,),CI,('incertezza','incerto'),'Exact uncertainty as to outcomes. From incerto, with -ezza following the earlier established negative in-.'),
3802:(584550,(1,),(),DI,('indegnita','indegno'),'Exact indignity concretely an unworthy act. Latin indignitas from indignus, in- preceding -itas. No fallback to a mechanistic parse dignitas prefixed in-.'),
3803:(449826,(0,),(),DI,('indignare','indegno'),'Exact transitive to cause indignation. Publisher resolves the malformed native parent indignis as indignus; earlier negative in- precedes indignari.'),
3889:(224024,(0,),(),k('dorm','latin-pivot:dormitorium','-torium'),('dormitorio',),'Exact communal sleeping room, not dormitory suburb. From Latin dormitorium based on dormire; instrumental/place formative -torium.'),
3890:(132847,(0,),(),k('dorm','latin-pivot:dormiens-lexicalized-adjective','-ens:lexicalized_present_participle',3869),('dormiente','https://tlio.ovi.cnr.it/voci/016381.htm'),'Exact adjective “who is asleep” as an independent dictionary headword. Treccani directly confirms participial use as adjective, while TLIO documents the earlier recipient use and cites Latin dormiens; not the homographic noun for timber or an inflected verb occurrence.'),
4536:(452915,(0,),(506094,),FR,('frammentazione','frammentare','frammento'),'Exact fragmenting or breaking into pieces. Frammentare derives from frammento, Latin fragmentum; earlier result noun precedes verb and later -azione.'),
4537:(None,(),(506094,),FR,('frammentare','frammento'),'Publisher gives exact verb to fragment/shard. Native head contributes only directed etymology because its sole definition is an editorial placeholder. Both derive from frammento < Latin fragmentum.'),
5794:(406355,(0,),(),k('jur','latin-pivot:jurisdictio','dictio:lexical_compound',5786),('giurisdizionale','giurisdizione'),'Exact jurisdictional adjective. Earlier Latin iuris dictio adds dictio relative to the jur family before Italian -ale.'),
5847:(7788,(0,),(),k('labor','latin-pivot:laboratorium','-torium'),('laboratorio',),'Exact laboratory for scientific investigation. Treccani explicitly derives medieval Latin laboratorium from laborare; -torium is the earliest noninflectional lexical formative.'),
5852:(16997,(0,),(),k('labor','prefix:together:con','con-',5850),('collaborazione','collaborare'),'Exact action/result of helping or participating together. Collaborare already continues Late Latin con- + laborare before Italian action suffix.'),
6057:(417364,(0,),(),LIB,('libertario','https://www.cnrtl.fr/etymologie/libertaire','https://www.cnrtl.fr/etymologie/libert%C3%A9'),'Exact libertarian adjective, not the noun homograph. French libertaire from liberté < Latin libertas; earliest suffix -tas relative to liber.'),
6058:(141285,(0,),(),LIB,('libertarismo','libertario','https://www.cnrtl.fr/etymologie/libertaire','https://www.cnrtl.fr/etymologie/libert%C3%A9'),'Exact doctrine prioritizing freedom over authority. From libertario, whose French root chain descends from already formed Latin libertas.'),
7016:(421113,(0,),(),ME,('commensurabile','commensurare','https://www.treccani.it/enciclopedia/misura_%28Dizionario-delle-Scienze-Fisiche%29/'),'Exact commensurable adjective: an exact ratio can be formed. Latin commensurare includes later con- on mensura; same -ura model as other independently documented recipients.'),
7017:(78662,(0,),(),ME,('misurazione','misurare','https://www.treccani.it/enciclopedia/misura_%28Dizionario-delle-Scienze-Fisiche%29/','https://accademiadellacrusca.it/it/consulenza/misura-e-misurazione/134'),'Exact process of measuring, not numerical result. Novel Italian misurazione follows misurare < Late Latin mensurare < mensura, earlier -ura than the later action suffix.'),
891:(137453,(0,),(),k('sent','prefix:before:pre','prae-'),('presentire',),'Exact forefeel; Latin prae- directly before sentire, no intermediate nominal formation.'),
892:(54517,(0,),(),k('sent','latin-pivot:sensibilis','-bilis',881),('insensibile','sensibile'),'Exact adjective lacking sensibility, not a substantive, and not only imperceptible. Latin negative in- is added after already lexicalized sensibilis from sentire.'),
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
