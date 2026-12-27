"""python r53_caramel_scopes.py recovered-r52.sqlite d423-reference.sqlite r53-caramel-proof.json.gz recovered-r53.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,gzip,re,unicodedata
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='492bbda0485f708ad5a65b158fb94ca6e028db716c9452a88cb41f0e93acd021';r=json.loads(gzip.decompress(pathlib.Path(proof).read_bytes()));assert len(r['files'])==30
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
route='documented:type3:caramel:heated-sugar';t='07601809-n'
assert not c.execute("select 1 from family where form like 'caramel%'").fetchone()
c.executescript("""create table r53_lexical_scope(route text references documented_lexical_route,scope text,conclusion text,note text,primary key(route,scope)) without rowid;
create table r53_primary_before_derivation(lang text primary key,word text,exact_primary_finding text,cpower real,eligible_derivative text,evidence text) without rowid;
create table r53_ingredient_complete_word(lang text primary key,word text,D int,L int,pass_graph int,counted int,evidence text) without rowid;
create table r53_rank_witness(lang text,filename text,lemma text,rank int,actual_form text,ipm real,primary key(lang,filename,lemma,rank,actual_form),foreign key(lang,filename) references r47_frequency_inventory(lang,path)) without rowid;""")
for row in r['files']:
 l,fn=row['language'],row['file'];assert c.execute('select git_blob from r47_frequency_inventory where lang=? and path=?',(l,fn)).fetchone()==(row['git_blob'],)
 for w,vals in row['hits'].items():
  for rank,actual,val in vals:c.execute('insert into r53_rank_witness values(?,?,?,?,?,?)',(l,fn,w,int(rank),actual,val))
def cap(l,w):return c.execute('select max(ipm) from r53_rank_witness where lang=? and lemma=?',(l,w)).fetchone()[0]
for l,w,v in [('en','caramel',2.483337),('de','karamell',1.11362),('de','karamelle',0.008175),('ru','карамель',1.713041),('ru','карамелька',1.131129)]:assert abs(cap(l,w)-v)<1e-8
c.execute('insert into documented_lexical_route values(?,?,?,?,?)',(route,'caramel','type3','AHD caramel (burnt sugar), Académie A9C0736, RAE caramelo 1a, Duden Karamell, Treccani caramello 1.','The broadly shared base for the heated sugar is distinct from the very narrow defined recipe of a firm milk/butter candy. Single lexical card: do not mint a second identical root or assert that the candy reading passes the whole-word test.'))
for l,w,hit,why in [('en','caramel',1,'https://ahdictionary.com/word/search.html?q=caramel — burnt sugar separately from the chewy sweet.'),('de','Karamell',1,'https://www.duden.de/rechtschreibung/Karamell — the heated and browned sugar.'),('fr','caramel',1,'https://www.dictionnaire-academie.fr/article/A9C0736 — browned sugar separately from a bonbon.'),('es','caramelo',1,'https://dle.rae.es/caramelo — melted and hardened sugar; the candy and the colour are separate.'),('it','caramello',1,'https://www.treccani.it/vocabolario/caramello/ — heat-treated sugar, not the general feminine sweet caramella.'),('ru','карамель',0,'No Russian vote needed for the unqualified heated-sugar sense; do not infer it from all uses of the Russian finished confection.')]:
 d,L,ok=calc('caramel',w);c.execute('insert into r53_ingredient_complete_word values(?,?,?,?,?,?,?)',(l,w,d,L,ok,int(ok and hit),why))
assert c.execute('select sum(counted) from r53_ingredient_complete_word').fetchone()==(5,)
rows=[
('en','caramel','noun exists in the exact candy sense, but ≤2.483337 across all five published sources, ALL meanings included; no qualifying primary',cap('en','caramel'),'caramelize','MorphyNet EN 14316; Cambridge caramelize. Relation stands even though heating sugar is NOT making the exact candy.'),
('de','Karamell / Karamelle','even allowing all meanings and spellings separately: Karamell ≤1.113620, Karamelle ≤0.008175, Karamellbonbon ≤0.043328; no 3 IPM primary',cap('de','karamell'),'karamellisieren','Duden Karamell / karamellisieren; lexical address exists and the base remains directly visible. German verb denotes sugar heating, no recipe equivalence required.'),
('ru','карамель / карамелька','карамель ≤1.713041; even its diminutive карамелька ≤1.131129. No noun reaches 3 regardless of the hard/soft culinary distinction',cap('ru','карамель'),'карамелизация','Академос РАН registers карамелизация/карамелизировать; MorphyNet ru row 45976, approved lists contain it. Do not equate it with a candy.'),
('fr','caramel','The Academy explicitly allows hard AND soft bonbons and milk OR chocolate; total frequency is not a frequency of the specific chewy dairy sweet.',None,None,'https://www.dictionnaire-academie.fr/article/A9C0736; pre-existing R19 caraméliser record conserved; no new derivative search in an unverified language.'),
('es','caramelo','RAE candy covers diverse fruit/herbal sweets, not an intrinsic requirement of milk/butter and chewy texture.',None,None,'https://dle.rae.es/caramelo; pre-existing R19 caramelizar remains an etymological witness, not a primary proof.'),
('it','caramello / caramella','Treccani distinguishes sugar/caramel colouring and caramella as a broad confection; compare separate mou. Generic noun totals cannot be assigned wholesale to the milk sweet.',None,None,'https://www.treccani.it/vocabolario/caramella/; https://www.treccani.it/vocabolario/mou/; pre-existing R19 caramellare is retained without opening a new Italian chain.')]
for l,w,finding,maxv,der,why in rows:c.execute('insert into r53_primary_before_derivation values(?,?,?,?,?,?)',(l,w,finding,maxv,der,why))
assert all(cap(l,w)>0 for l,w in [('en','caramelize'),('de','karamellisieren'),('ru','карамелизация')])
assert r['additional_national_forms']['rus']['fields'][:2]==['карамелизовать','карамелизация']
c.execute('insert into r53_lexical_scope values(?,?,?,?)',(route,'burnt/cooked sugar','complete-word type 3 in five documented controls','No derivative search for this whole-word internationalism.'))
c.execute('insert into r53_lexical_scope values(?,?,?,?)',(route,t,'three non-full languages with morphologically supported derivatives for the narrower historic R19 candy proposal','Record positive ordinary-profile evidence under the same base. This does not standardize a second independent caramel stem or claim that a particular recipe is the normative meaning of the whole base: p15 requires checking real distribution of polysemy, independently of derivation.'))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r52_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='07601809-n' and p.donor_form='caramelo' and p.donor_language in ('es','pt','roa-opt') then 'R53_one_complete_word_base_narrow_candy_candidate_tested_kinship_preserved' else p.latest_disposition end latest_disposition from r52_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(52,)
assert c.execute("select latest_disposition from current_candidate_source_disposition where target_synset='07601809-n' and donor_form='calamus'").fetchone()==('individual_source_sense_review_outstanding',)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for tab,n in [('current_boundary_eligible_family',140),('current_boundary_model',4078),('current_boundary_entry',8279)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
