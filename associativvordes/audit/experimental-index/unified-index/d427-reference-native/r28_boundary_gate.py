"""python r28_boundary_gate.py recovered-r27.sqlite d423-reference.sqlite recovered-r28.sqlite"""
import hashlib,sys,sqlite3,shutil,pathlib
src,ref,dest=sys.argv[1:]
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='48686772e4214fc8f59ca26fe73fc010ff8a2b7746b4dec35314bb1001f69925'
assert not pathlib.Path(dest).exists();shutil.copyfile(src,dest)
c=sqlite3.connect(dest);c.execute('attach ? as exemplar',(ref,));c.execute('pragma foreign_keys=on')
cases={
'abol':('aboleo','hold','Possible historical ab-; no verified contemporary base for the requested sense. Do not equate ab- with an Interal prefix by spelling.'),
'astr':('astrum','pass','astr- excludes Latin noun ending -um.'),
'atom':('§ p28','example','Methodology itself tests atom; Greek internal history does not remove this procedural example.'),
'autumn':('autumnus','pass','autumn- excludes nominal ending -us; no lexical -mn suffix matching the sense is established.'),
'cerebr':('cerebrum','pass','cerebr- excludes noun ending -um.'),
'circul':('circulus','hold','Latin diminutive of circus; -ulus is not thereby an Interal suffix. Require evidence for lexicalized whole span or an independent current analysis.'),
'defin':('definio','duplicate:fin','de- is in §83; defining a word is directly documented in the protected fin family, including EN define and IT definire.'),
'digit':('digitus','pass','digit- excludes noun ending -us; final -it is not evidence of an Interal suffix with its specified meaning.'),
'equ':('equus','pass','equ- excludes noun ending -us.'),
'fel':('feles','pass','fel- in Latin oblique felis; classification of national cat terms remains separate.'),
'femor':('femur','pass','femor- is the oblique stem (femoris), not removal or addition of an agentive suffix.'),
'frater':('frater','pass','frater/fratr- is a kinship stem; final letters er do not signify the productive Interal agent suffix. Standardization is separate.'),
'invest':('investio','duplicate:vest','§83 in-, p65 no.174 Investir; D423 vest includes the financial EN invest sense verbatim.'),
'invit':('invito','hold','Initial in- alone does not establish a separable base corresponding to inviting. Do not use uncertain historical reconstructions as automatic segmentation.'),
'line':('linea','hold','Latin linea is connected to linum (flax); the line sense is attested, the proposed independent span needs comparison rather than transfer of the entire loan.'),
'lun':('luna','pass','lun- excludes noun ending -a.'),
'mar':('mare','pass','mar- of mare (maris); no separate lexical suffix established.'),
'mur':('murus','pass','mur- excludes noun ending -us.'),
'nas':('nasus','pass','nas- excludes noun ending -us.'),
'noct':('nox','pass','noct- is the oblique stem (noctis).'),
'pun':('punio','hold','Denominal relation to poena; compare the sound variants and the family sense before accepting independent verbal root span.'),
'test':('§ p28','example','Explicit test case in methodology for this target, not a normative choice.'),
'urb':('urbs','pass','urb- is the oblique stem (urbis).')}
c.executescript("""
create table root_boundary_gate(family_id text primary key, span text not null, sense text not null, source text not null, verdict text not null check(verdict in ('pass','example','hold','duplicate:fin','duplicate:vest')), analysis text not null check(length(analysis)>20)) without rowid;
create table r28_reference_family(id text primary key) without rowid;
insert into r28_reference_family select id from exemplar.family;
create table r28_native_family_route(source_family text primary key references family, canonical_family text not null references family, evidence text not null) without rowid;
""")
rows=c.execute('select id,form,target from family where id not in(select id from exemplar.family)').fetchall();assert set(x[1] for x in rows)==set(cases) and len(rows)==23
for i,f,t in sorted(rows):
 lemma,v,why=cases[f];s='Interal methodology p28' if lemma.startswith('§') else 'https://cld.bbaw.de/lemma/lat/'+lemma
 c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(i,f,t,s,v,why))
 if v.startswith('duplicate:'):c.execute('insert into r28_native_family_route values(?,?,?)',(i,'et11:family:'+v.split(':')[1],why))
c.executescript("""
create view current_boundary_eligible_family as select f.* from family f where exists(select 1 from r28_reference_family r where r.id=f.id) or exists(select 1 from root_boundary_gate g where g.family_id=f.id and g.span=f.form and g.sense=f.target and g.verdict in ('pass','example'));
create view current_boundary_model as select m.* from model m join current_boundary_eligible_family f on f.id=m.family;
create view current_boundary_entry as select e.* from entry e join current_boundary_model m on m.id=e.model;
create view current_routed_word_evidence as select h.*,r.canonical_family as canonical_family from history h join r28_native_family_route r on r.source_family=h.family;
create trigger require_boundary_before_family before insert on family when not exists(select 1 from root_boundary_gate where family_id=new.id and span=new.form and sense=new.target and verdict in ('pass','example')) begin select raise(abort,'root boundary review required before family'); end;
create trigger require_boundary_before_primary before insert on history when new.role='primary' and not exists(select 1 from current_boundary_eligible_family f where f.id=new.family) begin select raise(abort,'root boundary review required before primary'); end;
create trigger require_boundary_before_primary_frequency before insert on recovery_primary_receipt when not exists(select 1 from current_boundary_eligible_family f where f.id=new.family) begin select raise(abort,'root boundary review required before frequency'); end;
create table candidate_frequency_work_order(family_id text not null,language text not null,lemma text not null,primary key(family_id,language,lemma)) without rowid;
create trigger require_boundary_before_frequency_work before insert on candidate_frequency_work_order when not exists(select 1 from current_boundary_eligible_family f where f.id=new.family_id) begin select raise(abort,'root boundary review required before frequency work'); end;
create trigger require_boundary_before_model before insert on model when not exists(select 1 from current_boundary_eligible_family f where f.id=new.family) begin select raise(abort,'root boundary review required before model'); end;
""")
for tbl in ['family','model','entry','history']:
 assert not c.execute('select * from exemplar.'+tbl+' except select * from main.'+tbl).fetchall()
assert c.execute("select count(*) from exemplar.family").fetchone()[0]==115
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()[0]==131
for form,w in [('fin','define'),('vest','invest')]:
 assert c.execute("select 1 from exemplar.history where family=? and language='en' and word=? and (gloss like '%money%' or gloss like '%определять%')",('et11:family:'+form,w)).fetchone()
for stmt in ["insert into candidate_frequency_work_order values('probe','en','probe')","insert into recovery_primary_receipt(member,family) values('probe','probe')","insert into family values('probe','probe','probe','probe')","insert into history(family,role) values('probe','primary')","insert into model values('probe','probe','en')"]:
 try:c.execute(stmt)
 except sqlite3.IntegrityError as e:assert 'root boundary' in str(e)
 else:raise AssertionError(stmt)
assert not c.execute('pragma foreign_key_check').fetchall();assert c.execute('pragma integrity_check').fetchone()==('ok',)
for t in ['current_boundary_eligible_family','current_boundary_model','current_boundary_entry','current_routed_word_evidence']:print(t,c.execute('select count(*) from '+t).fetchone()[0])
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dest,'rb'),'sha256').hexdigest())
