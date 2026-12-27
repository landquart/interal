"""Append individual internationalism decisions to R28; no root or frequency added.
python r29_sense_routes.py recovered-r28.sqlite recovered-r29.sqlite"""
import hashlib,sys,sqlite3,shutil,pathlib,json,unicodedata,re
src,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='0d0b6b3de0e3c7750c10e2f9383fcad43de8039d4026b378fe426e005bbcd45b'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on')
langs='en de fr es it ru'.split()
cases=[
('06497459-n','alfabet','alphabet Alphabet alphabet alfabeto alfabeto алфавит','Набор букв для записи языка, не почерк, не порядок сам по себе. Основа alphabet, разрешённая орфография ph/f; не создаёт корень alf-.','Methodology §94; PWN30 06497459-n'),
('05064827-n','symmetria','symmetry Symmetrie symétrie simetría simmetria симметрия','Геометрическая зеркальная симметрия, не любое сходство; Duden значение 1.','https://www.duden.de/rechtschreibung/Symmetrie'),
('13898315-n','symmetria','symmetry Symmetrie symétrie simetría simmetria симметрия','Соразмерность частей целого, не только осевая симметрия; Duden значение 2.','https://www.treccani.it/enciclopedia/simmetria_%28Enciclopedia-dei-ragazzi%29/'),
('10483890-n','propheta','prophet Prophet prophète profeta profeta пророк','Тот, кто возвещает волю божества; не автоматически любой человек, предсказывающий будущее.','https://www.treccani.it/vocabolario/profeta/'),
('00298161-n','tourisme','tourism Tourismus tourisme turismo turismo туризм','Деятельность и услуги по обслуживанию туристов, не конкретная поездка. FR tourisme — национальная опорная форма.','PWN30:00298161-n; https://dle.rae.es/turismo'),
('05984936-n','cultura','culture Kultur culture cultura cultura культура','Знания и ценности, разделяемые обществом; не агрокультура и не процесс занятия искусством. ES/IT cultura — засвидетельствованная форма.','PWN30:05984936-n; https://dle.rae.es/cultura'),
('06791372-n','signale','signal Signal signal señal segnale сигнал','Невербальный сигнал, передающий сообщение; не условный знак на письме и не всякое латинское signum.','https://www.treccani.it/vocabolario/ricerca/segnale/')]
def norm(w):
 cv=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','e','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','','y','','e','yu','ya']))
 return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',''.join(cv.get(i,i) for i in w.lower())))
def calc(x,y):
 a,b=norm(x),norm(y);v=list(range(len(b)+1))
 for ch in a:
  n=[v[0]+1]
  for j,other in enumerate(b):n.append(min(n[-1]+1,v[j+1]+1,v[j]+int(ch!=other)))
  v=n
 d,L=v[-1],max(len(a),len(b));return d,L,int(d==0 if min(len(a),len(b))<4 else d<=2 and 4*d<=L)
c.executescript("""
create table r29_target_word(target text primary key,word text not null,scope text not null,source text not null) without rowid;
create table r29_target_language(target text references r29_target_word,language text,national_word text not null,D int,L int,pass int,source text not null,primary key(target,language)) without rowid;
""")
extra={('05064827-n','de'):'https://www.duden.de/rechtschreibung/Symmetrie',('05064827-n','es'):'https://dle.rae.es/simetría',('13898315-n','de'):'https://www.duden.de/rechtschreibung/Symmetrie',('13898315-n','ru'):'https://gramota.ru/poisk?query=симметрия&mode=slovari',('10483890-n','ru'):'https://gramota.ru/poisk?query=пророк&mode=slovari'}
for t,f,words,scope,url in cases:
 c.execute('insert into r29_target_word values(?,?,?,?)',(t,f,scope,url))
 for l,w in zip(langs,words.split()):
  c.execute('insert into r29_target_language values(?,?,?,?,?,?,?)',(t,l,w,*calc(f,w),extra.get((t,l),'R18 target-aligned lexical slot '+l+':PWN30:'+t)))
 assert c.execute('select count(*),sum(pass) from r29_target_language where target=?',(t,)).fetchone() in [(6,5),(6,6)]
c.executescript("""drop view current_candidate_source_disposition;
create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r29_target_word w where w.target=p.target_synset) then 'R29_exact_target_passes_internationalism_not_new_associative_root' else p.latest_disposition end latest_disposition from r26_current_source_status p;
""")
print(c.execute('select latest_disposition,count(*) from current_candidate_source_disposition group by latest_disposition').fetchall())
assert c.execute("select count(*) from current_candidate_source_disposition").fetchone()[0]==287
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()[0]==131
assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
