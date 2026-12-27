"""python r37_national_and_affix.py recovered-r36.sqlite d423-reference.sqlite recovered-r37.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,ast,re,unicodedata
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='0257b178a0eaf236908e6beb82319283ab79a9e2e7e7d1bc511ab4d7aaad7f5e'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r37_individual_decision(target text references exact_target_semantic_source,language text,donor text,route text,why text,source text,primary key(target,language,donor)) without rowid;
create table r37_six_language_test(target text references exact_target_semantic_source,lang text,reference_form text,national_word text,D int,L int,passed_form int,scope text not null,source text not null,primary key(target,lang)) without rowid;
""")
def add(t,l,d,v,why,url):
 assert c.execute("select 1 from current_candidate_source_disposition where (target_synset,donor_language,donor_form)=(?,?,?) and latest_disposition='individual_source_sense_review_outstanding'",(t,l,d)).fetchone()
 c.execute('insert into r37_individual_decision values(?,?,?,?,?,?)',(t,l,d,v,why,url))
lang='en de fr es it ru'.split()
labels=[
('09893191-n','capitain','captain Hauptmann capitaine capitán capitano капитан','Army rank below major, above lieutenant; German Hauptmann, not navy/merchant captain.','https://anglo-norman.net/entry/capetain; https://www.ahdictionary.com/word/search.html?q=captain; https://www.larousse.fr/dictionnaires/college/capitaine/6394; https://www.treccani.it/vocabolario/capitano/; https://dle.rae.es/capitán; RuWordNet national rank.'),
('10298912-n','capitain','captain Kapitän capitaine capitán capitano капитан','Shipmaster, specifically of a merchant vessel; the technical qualification is separate from navy rank. Historical full form capitain attested in the Anglo-Norman Dictionary for the shipmaster.','https://anglo-norman.net/entry/capetain; https://www.larousse.fr/dictionnaires/college/capitaine/6394; https://www.treccani.it/vocabolario/capitano/; https://www.duden.de/rechtschreibung/Kapitaen; https://dle.rae.es/capitán'),
('09820263-n','athleta','athlete Athlet athlète atleta atleta атлет','A trained sports competitor; not just a muscleman, a track athlete, or a Roman athlete. Mexican Spanish documents broad athletic training; contemporary Spanish equestrian competition explicitly uses atleta for its competitors, excluding a track-only interpretation.','https://dle.rae.es/atleta; https://dem.colmex.mx/ver/atleta; https://fedecuestre.com/wp-content/uploads/2025/10/Aprobado-REGLAMENTO-GENERAL-FEC-2025asamblea17sept2025.pdf#page=52; https://www.duden.de/rechtschreibung/Athlet (Wettkämpfer); https://www.treccani.it/vocabolario/ricerca/atleta/; RuWordNet:1626-N-122766'),
('08248157-n','orchestr','orchestra Orchester orchestre orquesta orchestra оркестр','Recorded Czech orchestr is a full noun, not a fictional truncation. Five orthographic matches, but the PWN30 source expressly includes string players. Some national orchestra senses include stringless ensembles: keeping this formal test out of final semantic acceptance here. Not the pit or the Greek place for dancing.','https://ssjc.ujc.cas.cz/search.php?heslo=orchestr&hsubstr=no; https://www.cnrtl.fr/definition/orchestre; https://www.duden.de/rechtschreibung/Orchester; https://www.treccani.it/vocabolario/orchestra/')]
for t,f,words,scope,url in labels:
 n=0
 for l,w in zip(lang,words.split()):
  d,L,ok=calc(f,w);c.execute('insert into r37_six_language_test values(?,?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,scope,url));n+=ok
 assert n>=5
 if t in ('09893191-n','10298912-n'):add(t,'la','caput','type3_attested_capitain_not_new_head_root',scope,url)
 if t=='09820263-n':
  for donor in ('ἀθλέω','ἀθλητής'):add(t,'grc',donor,'type3_broad_spanish_and_german_competitor_confirmed',scope,url)
add('00364629-v','fr','pasteuriser','eponym_plus_interal_verbal_formant_not_whole_root','TLFi explicitly derives the verb from the personal name Pasteur + -iser, likewise RAE. Interal §82 gives -is/ar. It is not a single ordinary/hybrid root for the technical process; no other root or automatic type-4 normalization is decreed here.','https://www.cnrtl.fr/etymologie/pasteuriser; https://dle.rae.es/pasteurizar')
for t in ('00404642-v','00710005-v','01651444-v','02432530-v','02448185-v'):
 add(t,'la-med','organizō','affixed_derivational_source_not_independent_root','The whole verb contains the historically documented -iz-/-iser formation (Interal §82 -isar). For contemporary arrangement/planning, TLFi separates the modern organe + -iser route from the Christian/medieval Latin musical reading. Do not equate playing an instrument with arranging an undertaking. Surviving organum/organon candidates and national words are not falsely ruled out.','https://www.cnrtl.fr/etymologie/organiser; https://www.treccani.it/vocabolario/organizzare/')
add('01158872-v','it','utilizzare','affixed_derivational_source_not_independent_root','Italian utilizzare derives from utile with -izzare, corresponding to Interal §82 -isar. Preserve the two other historical proposals for the underlying element; this does not prove that the national noun utile equals the action of using.','https://www.treccani.it/vocabolario/utilizzare/')
for l,d in [('it','improvvisare'),('it','improvviso'),('la','improvisus')]:
 add('01728840-v',l,d,'affixed_source_not_an_independent_root','The national verb is derived from improvviso, historically Latin in-/im- + provisus (not foreseen). The negative prefix is documented in Interal §83 with im- before p in §103. Distinguish the existing lexical verb perform without preparation from an internally unanalysed new root. No automatic transfer to a seeing family.','https://www.treccani.it/vocabolario/improvvisare/; https://cld.bbaw.de/lemma/lat/improvisus; https://www.cnrtl.fr/etymologie/improviser')
add('00996328-v','la','ēmendāre','affixed_source_not_an_independent_root','Latin ē-mendō from mendum, fault: take a fault out. The function of ex- is independently documented in Interal §83 and its assimilation before m in §103. A statute amendment is not in every case correcting a fault; no modern forms have been transferred to a hypothetical mend- by spelling alone.','https://cld.bbaw.de/lemma/lat/emendo; https://www.cnrtl.fr/etymologie/amender')
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r36_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,coalesce('R37_'||w.route,p.latest_disposition) latest_disposition from r36_current_source_status p left join r37_individual_decision w on (w.target,w.language,w.donor)=(p.target_synset,p.donor_language,p.donor_form)""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(103,)
assert c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()==(97,)
assert c.execute('select count(*) from r37_individual_decision').fetchone()==(15,)
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(136,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
