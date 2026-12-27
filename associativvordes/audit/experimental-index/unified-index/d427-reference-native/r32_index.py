"""python r32_index.py recovered-r31.sqlite d423-reference.sqlite r32-school-proof.json recovered-r32.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='31da20b21b03b357d58ef1b18423617929584dde8f53dee819f2bbee94371075'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table documented_lexical_route(family_id text primary key,canonical_root text not null,method_type text,source text not null,notes text not null) without rowid;
create table r32_word_not_root(target text,donor_language text,donor_form text,span text not null,derivational_component text not null,source text not null,primary key(target,donor_language,donor_form)) without rowid;
create table r32_confirmed_lemma_scope(family_id text references root_boundary_gate,lang text,lemma text,source text,n int,k int,N_corpus int,M_frame int,max_loss int,lower_ipm real,proof text not null,primary key(family_id,lang,lemma,source), foreign key(family_id,lang,lemma) references candidate_frequency_work_order(family_id,language,lemma)) without rowid;
""")
fid='candidate:la:frater:concepticon:1262';assert c.execute("select form,target from family where id=?",(fid,)).fetchone()==('frater','брат')
c.execute('insert into documented_lexical_route values(?,?,?,?,?)',(fid,'brater','type1','Методология, с.13 (тип 1), с.81 (brateren dom), с.109 §80 (brater, bratria).','frater is an inherited Latin correspondence/retrieval handle, not a rival norm. All three original memberships are retained; they are not automatically transferred as type-2 membership evidence.'))
nid='candidate:la:nox:PWN30:15167027-n';assert c.execute('select form from family where id=?',(nid,)).fetchone()==('noct',)
c.execute('insert into documented_lexical_route values(?,?,?,?,?)',(nid,'noct',None,'Методология, с.93 §36: noctim, ночью.','The adverbial example evidences the modern span noct-; it does not explicitly classify it by lexical type.'))
v=c.execute("select sql from sqlite_master where name='current_boundary_eligible_family'").fetchone()[0];c.execute('drop view current_boundary_eligible_family');c.execute(v.replace('where exists(select 1 from r28','where not exists(select 1 from documented_lexical_route q where q.family_id=f.id and q.method_type is not null and q.method_type!=\'type2\') and (exists(select 1 from r28')+')')
c.executescript("""
create view retained_non_type2_word_evidence as select q.canonical_root,q.method_type,m.language,e.* from documented_lexical_route q join model m on m.family=q.family_id join entry e on e.model=m.id where q.method_type is not null and q.method_type!='type2';
drop trigger require_boundary_before_frequency_work;
create trigger require_boundary_before_frequency_work before insert on candidate_frequency_work_order when not exists(select 1 from current_boundary_eligible_family f where f.id=new.family_id) and not exists(select 1 from root_boundary_gate g where g.family_id=new.family_id and g.verdict in ('pass','example') and not exists(select 1 from documented_lexical_route d where d.family_id=g.family_id and d.method_type is not null and d.method_type!='type2')) begin select raise(abort,'root boundary review and eligible lexical type required before frequency work'); end;
""")
assert c.execute('select count(*) from retained_non_type2_word_evidence').fetchone()==(3,)
for rejected in [fid,'unreviewed']:
 try:c.execute("insert into candidate_frequency_work_order values(?,'en','test')",(rejected,))
 except sqlite3.IntegrityError:pass
 else:raise AssertionError(rejected)
c.execute("insert into r32_word_not_root values('09812338-n','it','artista','art-','-ist-','Методология §80 с.109; MorphyNet EN art/artist N/N -ist suffix line 212490; TLFi/DMF -iste; it artista. Do not equate all national Artist/артист readings with creative artist.')")
for t,target in [('08276720-n','учебное заведение'),('04146050-n','здание школы')]:
 f='candidate:la:schola:PWN30:'+t;c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'schol',target,'https://www.cnrtl.fr/etymologie/escole; https://www.duden.de/rechtschreibung/Schule','pass','Historical schola (< Greek scholē) is documented for education, with grammatical ending -a outside this tested span. No demonstrable Interal lexical affix inside schol-. National shifts and the proposed spelling are not assumed by this search label.'))
qs=json.load(open(proof));assert all(t in qs for t in ('english_raw_sha256','italian_exact_raw_sha256','french_209_verified_block_hashes'))
for r in qs['rows']:
 n,k,M,N,loss=[r[w] for w in ('sample_n','strictly_confirmed','frame_M','N','max_possible_loss')];z=1.96;p=k/n
 floor=(M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)-loss)*1e6/N
 assert n==64 and floor>=3 and abs(floor-r['lower_ipm'])<1e-10
 f='candidate:la:schola:PWN30:'+r['target'];c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,r['language'],r['lemma']))
 c.execute('insert into r32_confirmed_lemma_scope values(?,?,?,?,?,?,?,?,?,?,?)',(f,r['language'],r['lemma'],r['corpus'],n,k,N,M,loss,floor,json.dumps(r,sort_keys=True,ensure_ascii=False)))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r31_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r32_word_not_root w where (w.target,w.donor_language,w.donor_form)=(p.target_synset,p.donor_language,p.donor_form)) then 'R32_affixed_artist_word_not_an_independent_root' else p.latest_disposition end latest_disposition from r31_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(146,)
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(135,)
print([c.execute('select count(*) from '+t).fetchone()[0] for t in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry')])
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
