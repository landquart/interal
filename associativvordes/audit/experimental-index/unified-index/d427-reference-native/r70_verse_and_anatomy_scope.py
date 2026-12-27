"""python r70_verse_and_anatomy_scope.py recovered-r69.sqlite d423-reference.sqlite recovered-r70.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='1825cd3897147e916423d40747c85f08d6cd09665290e04d3d77167bb297f292'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r70_verse_compatible_word(l text primary key,word text,reference_form text,d int,len int,form int,sense int,source text) without rowid;
create table r70_anatomy_scope_guard(test text primary key,allowed_use text,evidence text) without rowid;""")
refs=[('en','poesy',1,'Collins American explicitly gives verse/metrical composition https://www.collinsdictionary.com/us/dictionary/english/poesy ; current register independently attested in an original book review, not historical quotation or a ring: https://www.csmonitor.com/Arts-Culture/Books/2018/0323/YA-novel-The-Poet-X-is-an-elegiac-meditation-on-poesy-and-religion . Do not treat old-fashioned style as unattested, nor use its low IPM for a primary N claim.'),
('de','Poesie',1,'Explicit specialist narrow verse-literature meaning in TU Wien GESTU terminology, distinguished from poetry in general: https://fachgebaerden.tsc.tuwien.ac.at/httpsfachgebaerdentsctuwienacatgebaerdenactionlist/prose/ ; Duden also distinguishes literary work from charm.'),
('fr','poésie',1,'CNRTL distinguishes literary genre governed by versification from figurative charm, written prose or poetic quality https://www.cnrtl.fr/definition/poésie .'),
('es','poesía',1,'MCR aligns poesía and verso with this exact regional sense; RAE distinguishes the poem/composition in verse from art in verse OR prose https://dle.rae.es/poesía . No figurative-climate reading is counted.'),
('it','poesia',1,'Treccani distinguishes verse texts (including as collective literary production) from a poetic quality in other art https://www.treccani.it/vocabolario/poesia/ .'),
('ru','поэзия',1,'RuWordNet exact reading, but fails graph to the attested Swedish whole comparison form. Do not count as sixth.')]
for l,w,hit,u in refs:
 d,L,ok=calc('poesi',w);c.execute('insert into r70_verse_compatible_word values(?,?,?,?,?,?,?,?)',(l,w,'poesi',d,L,ok,hit,u))
assert c.execute('select sum(form*sense) from r70_verse_compatible_word').fetchone()==(5,)
c.execute("insert into r70_anatomy_scope_guard values(?,?,?)",('zootomia','formal match does NOT imply an exact solution','Collins gives a nonhuman-only reading and can distinguish the act of dissecting from anatomy as a discipline; https://www.collinsdictionary.com/dictionary/english/zootomy; Treccani distinguishes zootomia from anthropotomia. PWN 06057539-n has clinical anatomy and applied anatomy among its child branches; do not silently exclude human anatomy from the animal kingdom, or include all plant anatomy. RAE zootomía does denote the study of animal anatomy but a single language is insufficient.'))
c.execute("insert into r70_anatomy_scope_guard values(?,?,?)",('Russian RNC 0.73','no direct transfer of sense frequency','https://sensefreq.ruslang.ru/w/RNC%20(nouns)/анатомия reports 0.73 for science of the structure of living organisms (not animal-only). Context audit and precise modern equivalence required.'))
c.execute("insert into r70_anatomy_scope_guard values(?,?,?)",('Swedish poesi','attested comparison word only; zero auxiliary language votes','Actual dictionary head for metrical literature and collected verse: Swedish Academy https://svenska.se/?id=lnr282028&q=poesi . Five counted votes are only EN, DE, FR, ES, IT.'))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r69_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='07092592-n' and p.donor_form='poesis' then 'R70_whole_modern_metrical_literature_word_in_five_controls' else p.latest_disposition end latest_disposition from r69_current_source_status p")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(14,)
for tab,n in [('current_boundary_eligible_family',143),('current_boundary_model',4090),('current_boundary_entry',8291)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
