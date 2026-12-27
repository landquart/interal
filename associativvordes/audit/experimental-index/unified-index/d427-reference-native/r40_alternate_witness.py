"""python r40_alternate_witness.py recovered-r39.sqlite d423-reference.sqlite recovered-r40.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,ast,re,unicodedata
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='cdb59eb156a763a6d2fb4270b6105350ca62ae3f6cdd9dfa642c54fbd72b2e33'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r40_target_review(target text references exact_target_semantic_source,language text,donor text,verdict text,scope text,reference text,primary key(target,language,donor)) without rowid;
create table r40_six_language_test(target text references exact_target_semantic_source,lang text,form text,national_word text,D int,L int,pass_graph int,counted int,primary key(target,lang)) without rowid;
create table r40_related_but_not_identical(target text,donor1 text,donor2 text,relationship text,non_decision text,primary key(target,donor1,donor2)) without rowid;
""")
ls='en de fr es it ru'.split()
labels=[
('10402417-n','partner','partner Partner partenaire partner partner партнёр','110111','A person sharing a business/partnership. In US Spanish ASALE gives precisely socio en un negocio o empresa; its Chilean close-friend and Puerto Rican colleague meanings were not counted. French partenaire is a translation but misses the distance threshold.','https://www.asale.org/damer/partner; https://temporalweb.asale.org/damer/partner; OMW14:PWN30:10402417-n; RuWordNet:деловой партнер'),
('05793554-n','fundament','foundation Fundament fondement fundamento fondamento фундамент','011111','Underlying assumptions/foundation of a system or argument. English foundation is semantically correct but need not be bent to a rare English fundament. German reference form is independently documented. The five counted languages use the abstract foundation reading, not the concrete footing; the root fund is already in D423.','https://www.duden.de/rechtschreibung/Fundament; https://www.cnrtl.fr/definition/fondement; https://dle.rae.es/fundamento; https://www.treccani.it/vocabolario/fondamento_res-f756dfcb-dff1-11eb-94e0-00271042e8d9/; https://gramota.ru/poisk?query=фундамент&mode=slovari'),
('10280130-n','virtuoso','virtuoso Virtuose virtuose virtuoso virtuoso виртуоз','111111','Artist displaying consummate skill, e.g. a master painter as well as a skilled musical performer. Do not equate this sense with all conductors or a virtuous person; the term can name a visual artist explicitly.','https://www.merriam-webster.com/dictionary/virtuoso; https://www.duden.de/rechtschreibung/Virtuose; https://www.larousse.fr/dictionnaires/francais/virtuose/82151; https://dle.rae.es/virtuoso; https://www.treccani.it/vocabolario/virtuosismo/; https://gramota.ru/poisk?query=виртуоз&mode=slovari')]
for t,f,words,bits,sc,url in labels:
 matches=0
 for l,w,bit in zip(ls,words.split(),bits):
  d,L,ok=calc(f,w);v=int(bit) and ok;c.execute('insert into r40_six_language_test values(?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,v));matches+=v
 assert matches>=5
 for la,word in c.execute("select donor_language,donor_form from current_candidate_source_disposition where target_synset=? and latest_disposition='individual_source_sense_review_outstanding'",(t,)).fetchall():
  c.execute('insert into r40_target_review values(?,?,?,?,?,?)',(t,la,word,'alternate_full_word_passes_exact_type3_target',sc,url))
for la,word,sc in [('grc','κάλαμος','Greek reed, not the specific chewy dairy candy. It occurs in one proposed remote origin.'),('la','canamella','A Latin word for sugarcane, from cane + honey; one proposed origin, not a second modern root of chewy candy.'),('la-lat','calamellus','Diminutive of calamus, the alternative proposed to canna mellis; not an independently visible modern sweet-specific root.')]:
 c.execute('insert into r40_target_review values(?,?,?,?,?,?)',('07601809-n',la,word,'remote_or_competing_source_not_separate_root_for_candy',sc+' The three still-open Romance caramelo directions are deliberately not excluded by this decision.','https://www.treccani.it/vocabolario/caramella/; https://www.cnrtl.fr/etymologie/canamelle; PWN30:07601809-n'))
for t in ('00404642-v','00710005-v','01651444-v','02432530-v','02448185-v'):
 c.execute('insert into r40_related_but_not_identical values(?,?,?,?,?)',(t,'grc:ὄργανον','la:organum','Greek loan into Latin; EtymDB2 links 368756/368757, not ten independent modern morphological branches. Three MorphyNet pointers EN 2766 / ES 314 / FR 294 are organize→organization type; FR row 21554 supplies organe→organiser.','National words are derivational, with first significant formant -is/-iz. Do not infer that the independent stem organ means all five actions; keep every underlying direction open for appropriate root/sense review.'))
 # No closure for these ten.
assert c.execute("select count(*) from exemplar.history where family='et11:family:fund' and id in ('et11:membership:4600','et11:membership:4608','et11:membership:4641')").fetchone()==(3,)
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r39_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,coalesce('R40_'||w.verdict,p.latest_disposition) latest_disposition from r39_current_source_status p left join r40_target_review w on (w.target,w.language,w.donor)=(p.target_synset,p.donor_language,p.donor_form)""")
assert c.execute('select count(*) from r40_target_review').fetchone()==(10,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(90,)
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(138,)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
