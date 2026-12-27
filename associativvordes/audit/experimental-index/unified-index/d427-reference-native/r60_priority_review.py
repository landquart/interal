"""python r60_priority_review.py recovered-r59.sqlite d423-reference.sqlite r60-priority.json recovered-r60.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='e24106858c12cd1f428a5d06408d65d1f119e0a224b73776970cc30fd25bdc41'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r60_priority(target text primary key,available int,agreement int,sense_lemma_sha256 text) without rowid;
create table r60_whole_word_receipt(target text,l text,comparison_word text,national_word text,d int,len int,vote int,evidence text, primary key(target,l)) without rowid;""")
p=json.load(open(fn));assert sum(n for k,n in p['all_hist'])==2896;c.executemany('insert into r60_priority values(?,?,?,?)',p['cases']);assert len(p['cases'])==79
for t,f,words,refs in [
('10127555-n','geograph','geographer Geograph géographe geógrafo geografo географ',['PWN3 10127555-n: geography expert, not an instrument or residence.','OdeNet 1.4 via exact ILI; also spelling Geograf.','WOLF geographic specialist exact 10127555-n.','Multilingual Central Repository precise same reading; national géografo here is written geógrafo.','https://www.treccani.it/vocabolario/geografo/ ; exact OMW IT geographical expert.','RuWordNet same target and национальная лемма географ, not география.']),
('10321882-n','misantropo','misanthrope Misanthrop misanthrope misántropo misantropo мизантроп',['PWN3 10321882-n dislikes people generally.','https://www.duden.de/rechtschreibung/Misanthrop plus OdeNet exact target.','https://www.dictionnaire-academie.fr/article/A9M2335 distinguishes genuine general antipathy, not just solitary habits.','MCR exact national lemma misántropo in this sense.','https://www.treccani.it/vocabolario/misantropo/ explicitly antipathy towards humanity alongside a broader unsociable sense.','RuWordNet same target along with человеконенавистник.'])]:
 for l,w,ref in zip('en de fr es it ru'.split(),words.split(),refs):
  d,L,ok=calc(f,w);c.execute('insert into r60_whole_word_receipt values(?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,ref))
 count=c.execute('select sum(vote) from r60_whole_word_receipt where target=?',(t,)).fetchone()[0];assert count>=5,(t,count)
 c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='R60_national_semantics_and_whole_word_checked' where target=?",(t,))
assert c.execute("select count(*) from r59_extended_queue where decision like 'R60%'").fetchone()==(4,)
assert c.execute("select count(*) from r59_remaining_national_word_lookups").fetchone()==(2874,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
