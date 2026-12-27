"""python r33_document_routes.py recovered-r32.sqlite d423-reference.sqlite recovered-r33.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='1b6a39eb1ec05ced21067932946b3d3ca00474bc21c4e147702f0c9131d70976'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r33_explicit_method_source(page int,heading text,item text,scope text,primary key(page,item)) without rowid;
create table r33_resolved_route(target text,donor_language text,donor_form text,route text,reason text,primary key(target,donor_language,donor_form)) without rowid;
create table candidate_method_preflight(family_id text primary key,method_receipt text not null check(length(method_receipt)>15),reference_receipt text not null check(length(reference_receipt)>15),conclusion text not null check(conclusion in ('proceed','already_established','narrower_reading_only','do_not_merge'))) without rowid;
create trigger require_methodology_and_reference_before_new_boundary before insert on root_boundary_gate when not exists(select 1 from candidate_method_preflight m where m.family_id=new.family_id and m.conclusion='proceed') begin select raise(abort,'check methodology and reference before new candidate boundary'); end;
""")
doc=[
(13,'Типы слов','brater','Прямо названо общим индоевропейским словом, не типом 2.'),(51,'Таблица спектра №12','Factor / Factoru','Деятель / фактор; не основание отождествить все значения фактора.'),(55,'Таблица спектра №60','Factor / Factoru','Деятель / множитель. Надо сохранить различение и языковое значение.'),(53,'Таблица спектра №36','Culturu / cultural','Культура; культурный. Из этого не следует один и тот же статус всех значений культивирования и вкусов.'),
(93,'§36','noctim','Ночью; удостоверяет основу, а не лексический тип.'),(94,'Правила чтения','historia','Пример написания, не справка о частоте значений история/хроника/совокупность записей.'),(99,'Служебные слова','caus','Потому что: не эквивалент существительного причина или обоснование.'),
(101,'§73','scola / educator ia','Обе формы переводятся школа; scola от ит. scuola, educatoria от educ- «учить» + -ori/a места. Корректная форма educatoria без пробела.'),(102,'§73, продолжение','educatoria / scola','Можно равноправно употреблять оба варианта, смысл учительного места может быть шире школы.'),(106,'Формообразование','caper / capter','Ряд форм глагола брать не даёт отождествить корень с лат. caput «голова».'),
(108,'§80','-er / -or','Суффикс лица или инструмента; не удалять по одному совпадению букв.'),(109,'§80','brater / bratria','Список корней и производная форма.'),(110,'§80','guvernar / guvernament','Управлять / правительство. Это свидетельство управляющей основы, не значение главы одного штата и не готовый нормативный термин губернатор.'),
(116,'§95','rhythm / ritm','Разрешённое орфографическое чередование, не самостоятельный выбор лексического типа.'),(117,'§96; §102','historia / istoria; mum(i)ificar','Орфография и сокращение, не утверждение всех значений хроники либо семьи мумии.')]
doc=[(p,h,('scola / educatoria' if i=='scola / educator ia' else i),s.replace(' Корректная форма educatoria без пробела.','')) for p,h,i,s in doc]
c.executemany('insert into r33_explicit_method_source values(?,?,?,?)',doc)
def add(t,lang,f,route,why):
 assert c.execute("select 1 from current_candidate_source_disposition where (target_synset,donor_language,donor_form)=(?,?,?) and latest_disposition='individual_source_sense_review_outstanding'",(t,lang,f)).fetchone()
 c.execute('insert into r33_resolved_route values(?,?,?,?,?)',(t,lang,f,route,why))
for t in ('08276720-n','04146050-n'):
 f='candidate:la:schola:PWN30:'+t;c.execute('insert into documented_lexical_route values(?,?,?,?,?)',(f,'scola','established_word_p73','Методология, §73 с.101–102; §55 с.96 scóler/scoléro.','scola, with equally usable educatoria; not a new unstandardized schol- root. School building versus institution still separated as corpus readings; no English homonym school of fish counted.'))
 c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'§73 с.101–102: scola / educatoria.','No independent schola family is present in protective reference D423.','already_established'))
 add(t,'la','schola','documented_scola_no_new_associative_root','The established word covers school. The document does not annotate identical national frequencies or fix sharply exclusive referents of its two alternatives.')
for t in ('13593219-n','13733402-n'):
 for f in ('facere','faciō','factor','factus'):
  add(t,'la',f,'documented_factoru_and_existing_fac_not_new_root','§80 agent -or and no.60 Factoru «множитель». For integer divisibility, an integer factor divides n with integral cofactor (MathWorld, Divisor); this does not assert that every use of divisor is Factoru. Earlier Latin facere/faciō and factus are not separate roots for the technical operand.')
assert c.execute("select id from exemplar.family where form='fac'").fetchone()==('et11:family:fac',)
add('02387486-v','la','educāre','documented_educ_not_new_root','§73 explicitly gives educ- учить in the educational institution example. No second root for supplying an education; the distinct cultivate/refine taste synset remains unresolved, not automatically a primary national verb.')
add('10140314-n','la','gubernator','documented_guvern_stem_agent_word_not_whole_root','Latin gubernator is the nomen agentis associated with gubernare; §80 documents guvernar, §80 p108 agent -or. A job title for a state executive does not become an independently admitted whole gubernator- root. Greek source NOT automatically classified by the Latin ending.')
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r32_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,coalesce((select 'R33_'||w.route from r33_resolved_route w where (w.target,w.donor_language,w.donor_form)=(p.target_synset,p.donor_language,p.donor_form)),p.latest_disposition) latest_disposition from r32_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(134,)
assert c.execute('select count(*) from r32_confirmed_lemma_scope').fetchone()==(5,)
try:c.execute("insert into root_boundary_gate values('probe','foo','foo','foo','pass','long enough but unproven boundary')")
except sqlite3.IntegrityError as e:assert 'methodology' in str(e)
else:raise AssertionError()
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(135,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
