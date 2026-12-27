"""python r57_same_art_family.py recovered-r56.sqlite d423-reference.sqlite r57-art-scopes-evidence.json recovered-r57.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='b1ec963f120c46ef3b9dc830288fa0b82bbba57e18b27e76d6fde8653bc3893a'
e=json.load(open(proof));f='candidate:la:ars:PWN30:02743547-n'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
assert c.execute("select form from current_boundary_eligible_family where id=?",(f,)).fetchone()==('art',)
c.executescript("""create table family_additional_semantic_scope(family text references family,scope text references exact_target_semantic_source,role text,description text,primary key(family,scope)) without rowid;
create table national_scope_primary_receipt(member text,family text,language text,scope text,part text,lower_ipm real,proof text,primary key(member,family,language,scope,part),foreign key(member,family,language,scope,part) references primary_operand_scope) without rowid;
create table r57_art_national_senses(lang text primary key,national_word text,evidence text) without rowid;
create table r57_secondary_chain_gate(family text,scope text,language text,status text,evidence text,primary key(family,scope,language),foreign key(family,scope) references family_additional_semantic_scope) without rowid;""")
ts={'00933420-n':'Художественная деятельность: создание эстетически значимых работ (не совокупность произведений).','05638987-n':'Освоенное мастерство, искусство делать что-либо (не врождённая одарённость сама по себе).'}
for t,desc in ts.items():c.execute('insert into family_additional_semantic_scope values(?,?,?,?)',(f,t,'same_root_additional_reading_no_nonprimary_chain_opened',desc))
sources=[
('en','art','English activity, works and learned skill are distinct: https://dictionary.cambridge.org/dictionary/english/art; PWN30:00933420-n, 02743547-n, 05638987-n.'),
('de','Kunst','Duden distinguishes creative activity, the products/works and acquired Können or Fertigkeit, https://www.duden.de/rechtschreibung/Kunst ; this German noun does not share the art root.'),
('fr','art','Larousse explicitly gives cultivated artistic practice and special practical ability, https://www.larousse.fr/dictionnaires/francais/art/5509 ; scope frequencies not pooled.'),
('es','arte','RAE distinguishes artistic making/expression and particular skill or mastery in doing something; https://dle.rae.es/arte .'),
('it','arte','Treccani distinguishes artistic work/creative practice and a capacity to deploy methods, not just works collected: https://www.treccani.it/vocabolario/arte/ .'),
('ru','искусство','National noncognate translation; no scope frequency of искусство transferred to Russian арт or to the four other languages.')]
c.executemany('insert into r57_art_national_senses values(?,?,?)',sources)
for t in ts:
 for l,w,_ in sources:c.execute('insert into r57_secondary_chain_gate values(?,?,?,?,?)',(f,t,l,'no_new_derivative_search','R35 gate was for collected artworks, never auto-transfer it. Confirm the applicable N/V profile in this new reading before a national derivative is sought.'))
for q in e:
 l,t,w=q['language'],q['target'],q['word'];n,M,N=q['n'],q['M'],q['N'];ys=q['positive_indices'];p=len(ys)/n;z=1.96;v=M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/N;assert abs(v-q['min_scope_ipm'])<1e-10 and v>=3 and len(set(ys))==len(ys)
 mid=c.execute('select primary_id from r35_family_national_status where family=? and lang=?',(f,l)).fetchone()[0];assert c.execute("select word from history where id=? and family=? and role='primary'",(mid,f)).fetchone()==(w,)
 c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,t,'n'));c.execute('insert into national_scope_primary_receipt values(?,?,?,?,?,?,?)',(mid,f,l,t,'n',v,json.dumps(q,sort_keys=True)))
 c.execute('update r57_secondary_chain_gate set status=? where family=? and scope=? and language=?',('primary_N_confirmed_do_not_search_derivatives; do_not_infer_other_applicable_POS_or_transfer_scope',f,t,l))
for t in ts:assert c.execute("select latest_disposition from current_candidate_source_disposition where target_synset=? and donor_form='artem'",(t,)).fetchone()==('individual_source_sense_review_outstanding',)
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r56_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.donor_language='la' and p.donor_form='artem' and exists(select 1 from family_additional_semantic_scope a where a.scope=p.target_synset and a.family='candidate:la:ars:PWN30:02743547-n') then 'R57_existing_art_family_extra_sense_frequencies_not_new_roots' else p.latest_disposition end latest_disposition from r56_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(32,)
assert c.execute("select count(*) from history h join current_boundary_eligible_family f on h.family=f.id where h.role='primary'").fetchone()==(186,)
assert c.execute('select count(*) from national_scope_primary_receipt').fetchone()==(3,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
