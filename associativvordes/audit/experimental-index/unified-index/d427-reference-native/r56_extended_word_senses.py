"""python r56_extended_word_senses.py recovered-r55.sqlite d423-reference.sqlite recovered-r56.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='e169ba35e7f96c007e091968589a1c142b77476fdc47529f59ce2c3ac79996f7'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r56_national_complete_words(target text references exact_target_semantic_source,lang text,candidate text,national_word text,D int,L int,pass_graph int,equivalent int,counted int,evidence text,primary key(target,lang)) without rowid;
create table r56_resolved_target(target text primary key references exact_target_semantic_source,counted int,scope text) without rowid;""")
cases=[
('10162991-n','boss','A person in charge. The broad responsible head, not an anatomical head or a specialized military grade.',[
('en','boss',1,'Cambridge explicitly distinguishes colloquial the person making the important decisions in a situation, including at home, from only a workplace title: https://dictionary.cambridge.org/dictionary/english/boss'),
('de','Boss',1,'OdeNet includes Boss for this precise target; https://www.duden.de/rechtschreibung/Boss'),
('fr','boss',1,'Le Robert: patron/chef; also contemporary editorial usage for camp heads, not only a business proprietor: https://dictionnaire.lerobert.com/definition/boss'),
('es','jefe',0,'Usual jefe; no Spanish loanword vote necessary or assumed.'),
('it','boss',1,'Treccani: head of an organization, most often but NOT necessarily criminal, plus the joking ordinary-manager use: https://www.treccani.it/vocabolario/boss_%28Sinonimi-e-Contrari%29/'),
('ru','босс',1,'RuWordNet:106609-N-193600, НАЧАЛЬНИК, not a game enemy.')]),
('07155661-n','dialect','Usage characteristic of a group; a broad national use must not be restricted to a local territory or exclusively to a profession.',[
('en','dialect',1,'PWN30:07155661-n target; distinguish from pronunciation/accent alone.'),
('de','Dialekt',1,'The usual regional term is not the sole national sense: Heike Wiese explicitly uses Dialekt for multiethnic urban youth usage across regions, supplementing standard regional dialects. See her research in APuZ: https://www.bpb.de/medien/32960/F2ZIO9.pdf#page=33'),
('fr','dialecte',1,'Larousse distinguishes shared language features and application to the vocabulary and syntactic rules of a social group. https://www.larousse.fr/dictionnaires/francais/dialecte/25174'),
('es','dialecto',1,'Instituto Cervantes publication distinguishes geographical dialects and social dialects under the single noun, not merely a special occupational jargon: https://cvc.cervantes.es/ensenanza/biblioteca_ELE/publicaciones_centros/PDF/sofia_2017/02_mitkova.pdf#page=3'),
('it','dialetto',0,'The national term is genuine and formally close, but local nonstandard languages and sociolects are not automatically interchangeable. No Italian vote needed; https://www.treccani.it/enciclopedia/varieta_%28Enciclopedia-dell%27Italiano%29/'),
('ru','диалект',1,'RuWordNet:117751-N-136862 explicitly includes local, social and professional varieties.')]),
('00923444-n','industria','Organized economic production for sale, including SERVICES as well as goods; not only manufacturing and not the unrelated virtue of diligence.',[
('en','industry',1,'PWN30:00923444-n defines the target as organized market production of goods and services.'),
('de','Industrie',0,'Do not transfer manufacturing alone to the whole scope. In the formal German economic classification the industry/services distinction is common; no German vote necessary.'),
('fr','industrie',1,'Modern French dictionary gives an activity producing goods/services for sale, not only factory processing (https://langue-francaise.tv5monde.com/decouvrir/dictionnaire/i/industrie); independent professional French usage includes equipment, business services and transport https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/8354452/industrie .'),
('es','industria',1,'Diccionario del español de México explicitly includes both production of objects and supplying services, with a hotel-industry example: https://dem.colmex.mx/ver/industria . Independent INEGI Spanish usage includes accommodation and passenger transport.'),
('it','industria',1,'Treccani distinguishes narrow secondary-sector industry from industrie di prestazione, including tourism, entertainment, transport and communications: https://www.treccani.it/vocabolario/industria/ .'),
('ru','индустрия',1,'Contemporary scholarly Russian explicitly defines the economic domain as organized production OR providing services, https://science.cfuv.ru/wp-content/uploads/2026/02/Диссертация-Шмаркова-М.-С._16.02.pdf#page=37 ; compare the current wording of 330-ФЗ ст. 3, which treats a creative industry as economic activity producing, distributing and marketing products including goods, works and services: https://base.garant.ru/409495175/5ac206a89ea76855804609cd950fcaf7/ . Citation is for national word use, not legal advice.')])]
for t,f,scope,rows in cases:
 for l,w,eq,src in rows:
  d,L,ok=calc(f,w);c.execute('insert into r56_national_complete_words values(?,?,?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,eq,int(ok and eq),src))
 n=c.execute('select sum(counted) from r56_national_complete_words where target=?',(t,)).fetchone()[0];assert n==5,(t,n)
 c.execute('insert into r56_resolved_target values(?,?,?)',(t,n,scope))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r55_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r56_resolved_target a where a.target=p.target_synset) then 'R56_exact_target_passes_five_country_complete_word_no_type2_chain_search' else p.latest_disposition end latest_disposition from r55_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(34,)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
