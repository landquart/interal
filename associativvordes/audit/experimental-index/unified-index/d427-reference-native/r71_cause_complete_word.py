"""python r71_cause_complete_word.py recovered-r70.sqlite d423-reference.sqlite recovered-r71.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='a575506a2b394c30712c466f6ac993e3d523a9257393802839fce5f3b23153db'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r71_actual_cause(l text primary key,word text,d int,len int,form int,sense_vote int,evidence text) without rowid;""")
refs=[('en','cause',1,'PWN3 07326557-n, events producing an outcome, not grounds for making a complaint.'),
('de','Causa',1,'Duden lists German feminine noun Causa explicitly as Grund, Ursache [eines Schadens, einer Vermögensänderung usw.] (not merely the legal action or ownership title) https://www.duden.de/rechtschreibung/Causa . Independent modern domain evidence: Hoefert/Klotter eds., medical-scientific passage distinguishes correlation from an event reliably producing a disease, labelled Causa: https://api.pageplace.de/preview/DT0400.9783958530195_A36620877/preview-9783958530195_A36620877.pdf#page=39 . German philosophical lexical source https://www.spektrum.de/lexikon/philosophie/causa/357 . Register restriction acknowledged; the physical antecedent→consequence relation is attested, not inferred from a trial.'),
('fr','cause',1,'Exact WOLF alignment; physical cause of an effect, not solely a case or defended political cause. https://www.cnrtl.fr/definition/cause'),
('es','causa',1,'Exact MCR; actual modern causa of death/disease independently verified, R65 lower 9.036 IPM. https://dle.rae.es/causa'),
('it','causa',1,'Exact OMW; cause that gives rise to a result, not a lawsuit or espoused ideal. https://www.treccani.it/vocabolario/causa/'),
('ru','причина',0,'Usual Russian noun nonmatching; no fourth-domain modern кауза assumption or borrowing needed.')]
for l,w,hit,u in refs:
 d,L,ok=calc('causa',w);c.execute('insert into r71_actual_cause values(?,?,?,?,?,?,?)',(l,w,d,L,ok,int(ok and hit),u))
assert c.execute('select sum(sense_vote) from r71_actual_cause').fetchone()==(5,)
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r70_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='07326557-n' and p.donor_form='causa' then 'R71_actual_causal_event_five_complete_words_other_grounds_target_remains_separate' else p.latest_disposition end latest_disposition from r70_current_source_status p")
assert c.execute("select latest_disposition from current_candidate_source_disposition where target_synset='06740402-n' and donor_form='causa'").fetchone()==('individual_source_sense_review_outstanding',)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(13,)
for tab,n in [('current_boundary_eligible_family',143),('current_boundary_model',4090),('current_boundary_entry',8291)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
