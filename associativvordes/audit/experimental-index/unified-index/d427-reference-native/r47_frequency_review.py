"""python r47_frequency_review.py recovered-r46.sqlite d423-reference.sqlite r47-source-pins.json r47_frequency_terms.json r47-frequency-receipt.json.gz recovered-r47.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,math,re,unicodedata,gzip
src,ref,pins,words,evidence,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='75c21176ac62a49a152da51974b461815d89ab29f04c85642dc8b41c30ff388b';p=json.load(open(pins));w=json.load(open(words));ev=json.loads(gzip.decompress(pathlib.Path(evidence).read_bytes()));assert ev['commit']==p['commit']=='b86ce188719d6ed257300f54e4261677b781b7af'
assert {(r['language'],r['file'],r['git_blob']) for r in ev['files']}=={(r['language'],r['file'],r['git_blob']) for r in p['files']}
assert len(ev['files'])==30 and sum(r['rows'] for r in ev['files'])==8713825 and sum(len(r['hits']) for r in ev['files'])==1356
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r47_frequency_inventory(lang text,path text,git_blob text not null,rank_rows int not null,primary key(lang,path)) without rowid;
create table r47_frequency_lemma(lang text,lemma text,primary key(lang,lemma)) without rowid;
create table r47_frequency_hit(lang text,path text,lemma text,rank int,actual_form text,ipm real,primary key(lang,path,lemma,rank,actual_form),foreign key(lang,path) references r47_frequency_inventory,foreign key(lang,lemma) references r47_frequency_lemma) without rowid;
create view r47_lemma_coverage as select q.lang,q.lemma,count(distinct h.path) positive_sources,max(h.ipm) highest_lemma_ipm from r47_frequency_lemma q left join r47_frequency_hit h on(q.lang,q.lemma)=(h.lang,h.lemma) group by q.lang,q.lemma;
create table r47_pore_forms(lang text primary key,word text,D int,L int,pass_graph int,counted int,source text) without rowid;
create table r47_preliminary_scope_check(target text,lang text,lemma text,observation text,primary key(target,lang,lemma)) without rowid;""")
for l,raw in w.items():c.executemany('insert into r47_frequency_lemma values(?,?)',[(l,i) for i in sorted(set(raw.casefold().split()))])
for r in ev['files']:
 l,p=r['language'],r['file'];c.execute('insert into r47_frequency_inventory values(?,?,?,?)',(l,p,r['git_blob'],r['rows']))
 for key,rows in r['hits'].items():
  for rank,actual,val in rows:
   assert val>0 and actual.casefold()==key;c.execute('insert into r47_frequency_hit values(?,?,?,?,?,?)',(l,p,key,int(rank),actual,val))
assert c.execute('select count(*) from r47_frequency_lemma').fetchone()==(328,)
pre=[
 ('05218630-n','de','mumie',2.858078,'Mumie has five actual positive sources, but the highest possible frequency across ALL readings is below the 3 IPM noun floor. Mumifizierung, a genuine derivational candidate, has positives in all five. Does not itself prove a hybrid family.'),
 ('10296832-n','de','märtyrer',5.764586,'The full lemma does clear 3 in some lists, contrary to an inference from German Mixed 2.188068 alone. Only religious martyrdom as defined by the exact target can count. A legal/political metonym need not qualify.'),
 ('10296832-n','ru','мартир',0.058845,'Real national observation of the bare putative form; even the highest all-reading total falls below 3. Other spells/national derivatives and the ordinarily used different word мученик are separate checks.'),
 ('05387544-n','de','pulmo',None,'Duden documents an independent anatomical noun Pulmo. Missing from all five released lists; NULL is deliberately NOT a corpus-zero or an upper bound. Independent evidence is needed before counting German as non-full in a new lung family.'),
 ('05387544-n','en','pulmo',0.003740,'Rare direct bare form actually occurs; it is not the common noun lung. Even its all-sense total does not attain 3 in the returned lists. Do not mix with pulmonary or pulmonology.')]
for t,l,word,expected,note in pre:
 got=c.execute('select highest_lemma_ipm from r47_lemma_coverage where lang=? and lemma=?',(l,word)).fetchone();assert got and (got[0] is None if expected is None else abs(got[0]-expected)<1e-8),(l,word,got)
 c.execute('insert into r47_preliminary_scope_check values(?,?,?,?)',(t,l,word,note))
for l,word,yes,source in [
('en','pore',1,'PWN30:05245906-n: specific small opening in animal skin or outer covering; not reading a book closely or a void in a material.'),
('de','Pore',1,'Brockhaus distinguishes pores in animal/human skin, outer skeleton and shell: https://brockhaus.de/ecs/julex/article/pore-biologie ; https://www.duden.de/rechtschreibung/Pore gives common skin context and Greek póros.'),
('fr','pore',1,'OMW1.4 French lemma aligned to PWN30:05245906-n; https://www.cnrtl.fr/definition/pore'),
('es','poro',1,'RAE poro1 explicitly mentions the surface of animals separately from plants and material interstices; poro2 (a gourd) is a different etymon. https://dle.rae.es/poro'),
('it','poro',1,'OMW1.4 Italian lemma PWN30:05245906-n; Treccani anatomy/zoology family of openings, not gaps in the soil. https://www.treccani.it/vocabolario/poro/'),
('ru','пора',0,'Pore use not conflated with high-frequency пора meaning a period/time. No Russian vote is necessary for the decision; no frequency of either homonym was transferred.')]:
 d,L,ok=calc('pore',word);c.execute('insert into r47_pore_forms values(?,?,?,?,?,?,?)',(l,word,d,L,ok,int(yes and ok),source))
assert c.execute('select sum(counted) from r47_pore_forms').fetchone()==(5,)
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r46_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='05245906-n' and p.donor_language='grc' and p.donor_form='πόρος' then 'R47_animal_covering_pore_passes_type3_not_the_stone_homonym' else p.latest_disposition end latest_disposition from r46_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(63,)
assert c.execute("select count(*) from outstanding_shared_lookup_jobs").fetchone()==(60,)
for tab,n in [('current_boundary_eligible_family',140),('current_boundary_model',4080),('current_boundary_entry',8281)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
