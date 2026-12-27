"""Resolve true same-sense national whole-words before deeper primary/derivative processing. Never bulk-approve lexical lookup proposals."""
import sqlite3,sys,pathlib,shutil,json,hashlib,ast,re,unicodedata,collections
from associative_candidate_selector import select
from associative_selector_native import store_result
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
src,dst,ref=sys.argv[1:];assert not pathlib.Path(dst).exists();assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='43b3592390b8f607c9abe80915dc7e46655825a46b186d5a9d812346d2f8b748'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));c.execute("create table r80_exact_whole_word(target text,lang text,comparison_word text,national_word text,distance int,comparison_length int,positive int,proof text,primary key(target,lang)) without rowid")
cases=[('06149484-n','economia','economics Ökonomie économie economía economia экономика','Наука о производстве, распределении и использовании благ; не хозяйственная система или экономия денег.','es','https://dle.rae.es/economía — disciplina que estudia la producción y distribución'),('07546844-n','misantropia','misanthropy Misanthropie misanthropie misantropía misantropia мизантропия','Ненависть/неприязнь к человечеству; не конкретный человек и не социальная изоляция.','it','https://www.treccani.it/vocabolario/misantropia/ — avversione verso gli altri uomini')]
for t,f,words,note,missing,manual in cases:
 for l,w in zip('en de fr es it ru'.split(),words.split()):
  d,n,ok=calc(f,w);proof=manual if l==missing else 'R60 direct exact target dictionary/PWN3 identifier '+t
  c.execute('insert into r80_exact_whole_word values(?,?,?,?,?,?,?,?)',(t,l,f,w,d,n,ok,note+' '+proof))
 assert c.execute('select sum(positive) from r80_exact_whole_word where target=?',(t,)).fetchone()==(5,)
 for tab in ('candidate_selector_blind_named','candidate_selector_blind_reverse'):c.execute("update "+tab+" set action='exclude_known_type3' where target=?",(t,))
 c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='r80_verified_national_sense' where target=? and action='national_complete_word_and_primaries_first'",(t,))
 affected=c.execute("update selection_expensive_work set work='exclude_exact_higher_type' where target=?",(t,)).rowcount
 assert affected>0
 case={'id':'r80:type3:'+t,'target':t,'earlier_type':{'type':3,'exact_scope_ref':'r80_exact_whole_word:'+t},'countries':{}};store_result(c,case,select(case));print(t,affected)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(171,)
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('sha',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
