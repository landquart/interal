"""python r42_precise_alternatives.py recovered-r41.sqlite d423-reference.sqlite r42-auxiliary-receipt.json recovered-r42.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,ast,re,unicodedata
src,ref,p,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='c79714d27b0f9658465e9b5df4a6ca1f9f0128bc0ef268a161adfd43fd402f9a'
aux=json.load(open(p));assert aux['open_meanings']==45 and aux['new_single_forms_beyond_national_inputs']==111 and len(aux['literal_max_five'])==3
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r42_target_resolution(target text primary key references exact_target_semantic_source,word text,exact_scope text,reason text,refs text) without rowid;
create table r42_scope_table(target text references r42_target_resolution,lang text,national_word text,D int,L int,pass_graph int,counted int,primary key(target,lang)) without rowid;
create table r42_auxiliary_screen(target text references exact_target_semantic_source,test text,lang text,source_word text,screen int,decision text,primary key(target,test)) without rowid;
""")
ls='en de fr es it ru'.split();cases=[
('04768028-n','periodicità','periodicity Periodizität périodicité periodicidad periodicità периодичность','111111','Regular occurrence at intervals, not a metre of music or length of one cycle. The Italian noun denotes a property, not the numerical interval reading.','https://www.duden.de/rechtschreibung/Periodizitaet; https://www.treccani.it/vocabolario/periodicita/; https://www.cnrtl.fr/definition/périodicité; https://dle.rae.es/periodicidad; RuWordNet:120593-N-162297'),
('05476915-n','hemisfere','hemisphere Hemisphäre hémisphère hemisferio emisfero гемисфера','111111','Precisely either half of the cerebrum. English hemisphere with the explicit optional ph→f (§94) provides a reproducible candidate, not an arbitrary intermediate string. Russian гемисфера is current medical usage, independently confirmed in the same context as полушарие; the German graph misses though the meaning is valid. Not a hemisphere of the Earth.','https://dictionary.cambridge.org/dictionary/english/hemisphere; https://www.larousse.fr/dictionnaires/francais/hémisphère/39504; PWN30/OMW1.4:05476915-n ES/IT; https://www.mediasphera.ru/issues/zhurnal-nevrologii-i-psikhiatrii-im-s-s-korsakova/2014/3/031997-72982014315'),
('00007347-n','agent','agent Agens agent agente agente агент','111101','An entity that acts as an efficient cause or active factor. Not the bare conjunction because and not specifically a commercial/secret representative. Interal p51 explicitly distinguishes Agent and Agentu; this test is not a judgment that their different roles are interchangeable. Italian person/agent noun vs adjective readings held out because five other exact nominal senses suffice.','https://www.merriam-webster.com/dictionary/agent; https://www.duden.de/rechtschreibung/Agens; https://www.cnrtl.fr/definition/agent; https://dle.rae.es/agente; RuWordNet:147757-N-132772 distinct from 121156-N-132772 and 8481-N-132772')]
for t,f,words,bits,sc,url in cases:
 c.execute('insert into r42_target_resolution values(?,?,?,?,?)',(t,f,sc,'six controls only, no normative spelling determination',url));n=0
 for l,w,bit in zip(ls,words.split(),bits):
  d,L,ok=calc(f,w);v=int(bit) and ok;c.execute('insert into r42_scope_table values(?,?,?,?,?,?,?)',(t,l,w,d,L,ok,v));n+=v
 assert n==5,(t,n)
for x in aux['literal_max_five']:
 t,w=x['target'],x['test'];why={'00923444-n':'Goods AND services vs narrower industrial manufacture. Formal 5 is not endorsed as a complete meaning check.','07092592-n':'Fifth formal match is English poesy: Cambridge old use and Collins archaic for the poetry meaning, so no robust 5 by this route.','07601809-n':'Specific chewy milk/butter candy vs caramelized sugar, hard candy, or caramel generally. Do not mix the sweet with its ingredient or texture.'}[t];l,sw=x['aux'][0];c.execute('insert into r42_auxiliary_screen values(?,?,?,?,?,?)',(t,w,l,sw,x['original_national_form_max'],why))
# Correct an earlier section label, without changing its observed page or the prior decision.
assert c.execute("select 1 from r33_explicit_method_source where page=117 and item like 'historia%'").fetchone()
c.execute("update r33_explicit_method_source set heading='§99 (silent h); §102 (contraction)' where page=117 and item like 'historia%'")
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r41_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r42_target_resolution w where w.target=p.target_synset) then 'R42_target_passed_type3_with_valid_alternate_or_documented_orthography' else p.latest_disposition end latest_disposition from r41_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(80,)
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(139,)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
