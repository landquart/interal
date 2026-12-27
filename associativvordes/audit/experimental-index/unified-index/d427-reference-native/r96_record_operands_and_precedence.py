"""Four newly measured operands (not four new families), plus one high-priority negative comparison on an exact organ-related target."""
import pathlib,json,hashlib,sqlite3,sys,shutil,ast,unicodedata,re
from associative_candidate_selector import select
from associative_selector_native import store_result
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'d','exec'))
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='11c1815a8aef5c0f1259640a01b95d0eef863d14ee31b6c518f98bb87ba69452' and not pathlib.Path(dst).exists();shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.execute('create table selection_present_distinct_verbs(target text,lang text,lemma text,lower_ipm real,receipt text,primary key(target,lang)) without rowid')
rows=json.load(open('r96-present-national-measurements.json'))
for k,r in rows.items():
 t,l=k.split(':');c.execute('insert into selection_present_distinct_verbs values(?,?,?,?,?)',(t,l,r['lemma'].split('/')[0],r['lower'],json.dumps(r,sort_keys=True,ensure_ascii=False)))
for t,l,w,f,receipt in c.execute("select target,language,word,lower_ipm,receipt from r64_exact_national_operand where target in ('00772967-v','00901103-v') and pos='v'"):
 c.execute('insert into selection_present_distinct_verbs values(?,?,?,?,?)',(t,l,w,f,receipt))
assert dict(c.execute('select target,count(*) from selection_present_distinct_verbs group by 1'))=={'00772967-v':4,'00901103-v':2}
# Saliva as the actual fluid is already a type 3, not an ordinary/hybrid nomination merely because learned sial- words exist.
t='05416198-n';X=[('en','saliva','Princeton WordNet3: 05416198-n, secretion itself.'),('de','Saliva','Langenscheidt German → English specifically classifies national German feminine Saliva = Speichel, not a quoted Latin-only name: https://en.langenscheidt.com/german-english/saliva'),('fr','salive','Académie française: exact fluid https://www.dictionnaire-academie.fr/article/A9S0262'),('es','saliva','RAE, liquid secreted in the mouth https://dle.rae.es/saliva'),('it','saliva','Treccani, https://www.treccani.it/vocabolario/saliva/'),('ru','слюна','RuWordNet exact scope. No need to count a transliteration of a Latin label.')]
for l,w,refv in X:
 d,n,ok=calc('saliva',w);c.execute('insert into r80_exact_whole_word values(?,?,?,?,?,?,?,?)',(t,l,'saliva',w,d,n,ok,refv))
assert c.execute('select sum(positive) from r80_exact_whole_word where target=?',(t,)).fetchone()==(5,)
q={'id':'r96:exact:saliva','target':t,'earlier_type':{'target':t,'type':3,'exact_scope_ref':'r80_exact_whole_word:05416198-n'}};store_result(c,q,select(q))
c.execute("update selection_alt_scope_queue set method_gate='stop_exact_previously_substantiated_type' where target=?",(t,));c.execute("update selection_expensive_work set work='exclude_exact_higher_type' where target=?",(t,));c.execute("update candidate_selector_blind_reverse set action='exclude_known_type3' where target=?",(t,));c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='r96_confirmed_national_German_Saliva' where target=? and action='national_complete_word_and_primaries_first'",(t,))
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(175,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA',sha(dst))
