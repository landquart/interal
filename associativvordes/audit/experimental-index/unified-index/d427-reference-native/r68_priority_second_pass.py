"""python r68_priority_second_pass.py recovered-r67.sqlite d423-reference.sqlite r68-sensefreq-aggregate.json recovered-r68.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='cb0bf6fd6e0521ab8e8b0610f957b2535c154a41631b0ebee6c2969ca6570272'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r68_national_complete_sense(target text,l text,comparison text,observed text,d int,len int,form int,sense int,crosscheck text,primary key(target,l)) without rowid;
create table r68_external_semantic_coverage(part text primary key,headwords int,mapped_scope_count int,mapped_headwords int,notes text) without rowid;""")
cases=[
('05840650-n','variant','variant Variante variante variante variante вариант','A slightly different form/version of something, not genetics specifically. PWN+national equivalents; https://dictionnaire.lerobert.com/definition/variante'),
('09791816-n','anarchist','anarchist Anarchist anarchiste anarquista anarchico анархист','Advocate of anarchism, not simply a disorderly person. Exact PWN/ILI senses; https://www.treccani.it/vocabolario/anarchico/'),
('09926246-n','clarinetist','clarinetist Klarinettist clarinettiste clarinetista clarinettista кларнетист','Player of the clarinet; not a maker or instrument. Spanish gap in OMW supplied by actual RAE https://dle.rae.es/clarinetista.'),
('09945319-n','communist','communist Kommunist communiste comunista comunista коммунист','Advocate of communism (doctrine), not proof of actual party membership. https://www.larousse.fr/dictionnaires/francais/communiste/17573 independently distinguishes these readings.'),
('09945603-n','communist','Communist Kommunist communiste comunista comunista коммунист','Member of a communist party; separate from sympathizers. Five attested national dictionary alignments excluding DE required for this particular sense. https://www.larousse.fr/dictionnaires/francais/communiste/17573'),
('10043643-n','economist','economist Ökonom économiste economista economista экономист','Specialist in economics, not simply someone who saves money; PWN and exact national senses; https://www.treccani.it/vocabolario/economista/'),
('10098245-n','flautist','flautist Flötist flûtiste flautista flautista флейтист','Player of a flute; does NOT decide whether the same whole word denotes the exact transverse instrument in five languages. https://dle.rae.es/flautista'),
('10380126-n','optimist','optimist Optimist optimiste optimista ottimista оптимист','Disposition to expect or interpret things favourably, not specifically an adherent of a metaphysical theory; see https://www.treccani.it/vocabolario/ottimista/ and https://dle.rae.es/optimista .'),
('10382825-n','organist','organist Organist organiste organista organista органист','Player of the musical instrument, not someone who makes organs or their pipes; Spanish https://dle.rae.es/organista. No transfer from owner organ=body organ needed.') ]
for t,word,line,detail in cases:
 for l,w in zip('en de fr es it ru'.split(),line.split()):
  d,L,ok=calc(word,w);sem=int(not ((t=='09945603-n' and l=='de') or (t=='10098245-n' and l=='ru')));c.execute('insert into r68_national_complete_sense values(?,?,?,?,?,?,?,?,?)',(t,l,word,w,d,L,ok,sem,detail))
 total=c.execute('select sum(form*sense) from r68_national_complete_sense where target=?',(t,)).fetchone()[0];assert total>=5,(t,total)
 assert c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='R68_scope_and_whole_word_distinct' where action='national_complete_word_and_primaries_first' and target=?",(t,)).rowcount>0
assert c.execute("select sum(pass_graph) from r48_organ_national").fetchone()==(6,)
assert c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='R48_owner_organ_exact_target_reused' where action='national_complete_word_and_primaries_first' and target='05297523-n'").rowcount==2
P=json.load(open(fn))
for k,v in P.items():
 c.execute('insert into r68_external_semantic_coverage values(?,?,?,?,?)',(k,v['national_headwords'],v['matched_targets'],v['unique_matching_headwords'],json.dumps(v,sort_keys=True)))
assert c.execute('select sum(mapped_scope_count) from r68_external_semantic_coverage').fetchone()==(219,)
assert c.execute("select count(*) from r59_remaining_national_word_lookups").fetchone()==(2864,)
for tab,n in [('current_boundary_eligible_family',142),('current_boundary_model',4087),('current_boundary_entry',8288)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
