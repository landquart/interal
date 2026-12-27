"""python r31_scope_routes.py recovered-r30.sqlite recovered-r31.sqlite — use beside r29_sense_routes.py"""
import sqlite3,pathlib,shutil,hashlib,sys,ast,re,unicodedata
src,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='f2b7a3e034c6fd11a958a2b95c279a4f9d36b65bbe2a64a16ba17ab1b8ee8243'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'r29-distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on')
ls='en de fr es it ru'.split()
rows=[
('05833840-n','idea','idea Idee idée idea idea идея','111111','Содержание мысли, а не только политическое убеждение. DE Duden Idee; RU RuWordNet 106464-N-138959.'),
('05891572-n','schema','schema Schema schéma esquema schema схема','111111','Предварительный, общий план, не обязательно чертёж. Т. Ф. Ефремова, статья Схема, значение 2, общий план построения или организации чего-либо.'),
('15289779-n','period','period Periode période período periodo период','111111','Время одного полного цикла повторяющегося процесса, не историческая эпоха, хоккейный период или пунктуация.'),
('05644727-n','economia','economy Sparsamkeit économie economía economia экономия','111111','Бережливое или рациональное расходование ресурсов, не народное хозяйство и не сэкономленный остаток. RU отдельно 112734-N-114542, не 149944-N-114542.'),
('05035961-n','energie','energy Energie énergie energía energia энергия','111111','Энергичность, проявляемая человеком в действии, не физическая величина; отличать от способности человека к активности.'),
('14050143-n','energie','energy Energie énergie energía energia энергия','111111','Жизненная энергия, способность к активной деятельности. Не механическая работа и не уже осуществлённое энергичное действие.'),
('07884567-n','alcohol','alcohol Alkohol alcool alcohol alcool алкоголь','111111','Алкогольные напитки, а не химический класс спиртов и не только водка. Ит. alcool — употребительная, хотя менее частая графическая форма alcol, не устаревшее написание alcohol.'),
('09820263-n','athleta','athlete Athlet athlète atleta atleta атлет','111011','Проверка с реальным латинским athleta: исп. atleta в RAE — участник античных игр, легкоатлет или мускулистый человек. Нельзя засчитать как любого спортсмена по выравниванию OMW.'),
('10480730-n','professor','professor Professor professeur profesor professore профессор','101110','Совпадение на письме 6/6 не означает эквивалентности всем членам преподавательского состава вуза. DE/RU не засчитаны из-за отдельного статуса профессора. Даже верхняя оценка 4/6; прочие клетки не являются утверждением точности.'),
('09839022-n','barde','bard Barde barde bardo bardo бард','101110','Лирический поэт вообще не эквивалентен DE певцу героических песен/исполнителю авторских песен или RU автору-исполнителю. Даже верхняя оценка остальных клеток даёт 4/6.')]
source={
'05833840-n':'PWN30:05833840-n | Duden https://www.duden.de/rechtschreibung/Idee | RuWordNet:106464-N-138959',
'05891572-n':'PWN30:05891572-n | Ефремова, Новый словарь русского языка, статья Схема: https://lexicography.online/explanatory/efremova/с/схема',
'15289779-n':'PWN30:15289779-n | https://www.duden.de/rechtschreibung/Periode | https://bibl.nngasu.ru/electronicresources/uch-metod/physics/850501.pdf#page=93',
'05644727-n':'PWN30:05644727-n | RuWordNet:112734-N-114542 | https://dle.rae.es/economía',
'05035961-n':'PWN30:05035961-n | https://www.duden.de/rechtschreibung/Energie | https://www.dictionnaire-academie.fr/article/A9E1519 | https://dle.rae.es/energía | https://www.treccani.it/vocabolario/energia/ | RuWordNet:147509-N-114725',
'14050143-n':'PWN30:14050143-n | same national dictionary articles in 05035961-n; physical and mental vigour sense, RuWordNet:147509-N-114725',
'07884567-n':'PWN30:07884567-n | https://www.duden.de/rechtschreibung/Alkohol | https://www.larousse.fr/dictionnaires/francais/alcool/2109 | https://dle.rae.es/alcohol | https://dizionario.internazionale.it/parola/alcol | https://www.treccani.it/vocabolario/alcol/ | RuWordNet:548-N-100382',
'09820263-n':'https://dle.rae.es/atleta | https://www.duden.de/rechtschreibung/Athlet | RuWordNet:1626-N-122766',
'10480730-n':'PWN30:10480730-n | https://www.duden.de/rechtschreibung/Professor | RuWordNet national concept not inferred from spelling',
'09839022-n':'PWN30:09839022-n | https://www.duden.de/rechtschreibung/Barde_Saenger'}
c.executescript("""
create table r31_scope_check(target text primary key,reference text,scope text,sources text,verdict text) without rowid;
create table r31_national_check(target text references r31_scope_check,lang text,form text,D int,L int,form_pass int,semantic_verdict text,primary key(target,lang)) without rowid;
""")
for t,f,words,mask,scope in rows:
 neg=t in ('09820263-n','10480730-n','09839022-n');count=0
 c.execute('insert into r31_scope_check values(?,?,?,?,?)',(t,f,scope,source[t],'no_route_from_form_upper_bound' if neg else 'internationalism_target_confirmed'))
 for l,w,bit in zip(ls,words.split(),mask):
  d,L,ok=calc(f,w);count+=ok*int(bit);c.execute('insert into r31_national_check values(?,?,?,?,?,?,?)',(t,l,w,d,L,ok,'not_equivalent' if bit=='0' else ('maximum_not_promoted' if neg else 'checked_exact_reading')))
 assert (count<5)==neg,(t,count)
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r30_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r31_scope_check w where w.target=p.target_synset and w.verdict='internationalism_target_confirmed') then 'R31_exact_target_passes_internationalism_not_new_associative_root' else p.latest_disposition end latest_disposition from r30_current_source_status p""")
print(c.execute("select latest_disposition,count(*) from current_candidate_source_disposition where latest_disposition like 'R31%' or latest_disposition like 'individual%' group by 1").fetchall())
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(136,)
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
