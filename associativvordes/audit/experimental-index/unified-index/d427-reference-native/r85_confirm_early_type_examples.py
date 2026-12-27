"""Owner-defined routes from the word-type chapter, not a rule that anything specialized or short is an automatic exclusion."""
import sqlite3,sys,hashlib,shutil,pathlib,zipfile
from associative_candidate_selector import select
from associative_selector_native import store_result
src,dst,ref=sys.argv[1:];sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(src)=='94e234e903183d08529b6c9c58519496934e9968ee06d950229e60bf8b2e2032' and not pathlib.Path(dst).exists()
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.execute('create table selection_method_type_example(target text primary key,word text,method_type int,scope text,proof text) without rowid')
for w,t,typ,note in [('sauna','04139395-n',4,'Finnish steam bath, not a company or unrelated homograph'),('vodka','07906111-n',4,'the drink, not a brand or its producer'),('in','Interal:normative:in:function_preposition',5,'служебный нормативный предлог in; английское существительное или сокращение IN сюда не переносятся')]:
 p='Авторская методология, глава «Алгоритм выбора типа слова», список примеров типа '+str(typ)+'; '+note
 evidence={'type':typ,'target':t,'exact_scope_ref':p}
 if typ==4:evidence['methodology_explicit_example_ref']=p
 else:evidence['functional_grammatical_ref']=p
 case={'id':'r85:explicit:'+t,'target':t,'earlier_type':evidence};r=select(case);assert r['status']=='earlier_type_'+str(typ)
 c.execute('insert into selection_method_type_example values(?,?,?,?,?)',(t,w,typ,note,p));store_result(c,case,r)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('sha',sha(dst))
