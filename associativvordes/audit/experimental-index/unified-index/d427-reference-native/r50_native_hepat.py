"""python r50_native_hepat.py recovered-r49.sqlite d423-reference.sqlite r50-liver-evidence.json.gz recovered-r50.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,gzip
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='f757ed4ddd4e66e2188b1b5c374dcedfc5386d54b426652e0e313f9ed0888e5b'
r=json.loads(gzip.decompress(pathlib.Path(proof).read_bytes()));assert r['r19']=={'ordinary':0,'hybrid':0} and r['r22']==0
t='05385534-n';f='candidate:grc:hepar:PWN30:'+t;g='печень как орган (не название пищи или заболевания)'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
assert not c.execute("select 1 from family where form in ('hepat','epat','hepar')").fetchone()
c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,r['wordnet_organ_pin'],json.dumps(['liver'])))
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'No pre-established hepat-/epat- family in the 115 protected or 24 current research families; no existing example found in the complete methodology. Everyday organ: liver, Leber, foie, hígado, fegato, печень. No common whole form in five controls, unlike some medical derivatives; do not make a disease or the adjective stand for the organ. Ordinary organ concept not confined to professional terminology. Germanic liver/Leber and Romance foie/hígado/fegato are different from a modern shared primary hepat word.','R19 and R22 returned no record for this exact target. PWN30 adjective 02740380-a hepatic points BACK to the noun as a pertainym; the outgoing noun pointer 02543149-a actually goes to bilious/liverish/livery and is not the hepatic witness. Establish the proposed root separately, then primary coverage before national chain development.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'hepat',g,'https://www.oxfordlearnersdictionaries.com/definition/english/hepatic; https://www.duden.de/rechtschreibung/Hepar; https://www.dictionnaire-academie.fr/article/A9H0475','pass','Greek hēpar (genitive hēpatos), hence a documented consonantal-stem alternation, not an Interal lexical suffix -at. Modern productive compounds use hepat-/epat-. The relational -ic/-ique/-ico is outside the root; botanical, colour and chemical homonyms cannot provide a primary organ noun. Working form only, no normative spelling vote.'))
c.execute('insert into family values(?,?,?,?)',(f,'hepat',g,'R50 potential ordinary; source-side reverse pertainym recovery beyond R19 AND R22; no A, no normative decision.'))
c.executescript("""create table r50_liver_country(family text references family,lang text,direct_noun text,operational_result text,primary key(family,lang)) without rowid;
create table r50_liver_member(mid text primary key references entry,lang text,source text) without rowid;
create table r50_word_records(lang text,filename text,stem text,rank int,actual_form text,ipm real,primary key(lang,filename,stem,rank,actual_form),foreign key(lang,filename) references r47_frequency_inventory(lang,path)) without rowid;
create table r50_retrieval_control(target text primary key references exact_target_semantic_source,r19_directed int,r22_directed int,reverse_adj text,adj_sha text,relation text) without rowid;""")
c.execute('insert into r50_retrieval_control values(?,?,?,?,?,?)',(t,0,0,'02740380-a',r['wordnet_hepatic_pin'],'WordNet pertainym (backslash) points from adjective hepatic to liver. Not equivalent to treating the noun-to-adj derivational + as that same edge.'))
for row in r['files']:
 l,fn=row['language'],row['file'];assert c.execute('select git_blob from r47_frequency_inventory where lang=? and path=?',(l,fn)).fetchone()==(row['git_blob'],)
 for w,vals in row['hits'].items():
  for rank,form,fr in vals:c.execute('insert into r50_word_records values(?,?,?,?,?,?)',(l,fn,w,int(rank),form,float(fr)))
def high(l,k):return c.execute('select max(ipm) from r50_word_records where lang=? and stem=?',(l,k.casefold())).fetchone()[0]
for l,w,v in [('en','hepar',0.00187),('en','hepa',0.300957),('fr','hépar',0.079833),('fr','hépate',0.005),('es','hepar',0.002806)]:assert abs(high(l,w)-v)<1e-8
assert r['ruwordnet']['10197-N-123826']==['ПЕЧЕНЬ','ПЕЧЕНЬ (ОРГАН)'] and r['ruwordnet']['109619-N-123826'][1]!='ПЕЧЕНЬ (ОРГАН)'
# Only the three decisive countries plus the Italian morphological countercheck currently authorize a national derivative. Keep the two other national candidates out of active chains while their primary status is not independently settled.
for l,w,st,note in [
('en','liver','not_full_proved','Even if every direct hepar observation denoted the organ, the available maximum across all readings is 0.001870; even unrelated hepa totals <=0.300957. Neither reaches 3. Hepatic is an adjective, not a primary noun.'),
('fr','foie','not_full_proved','Académie describes hépat(o)- as a combining element, not a free organ noun. Even assigning every observation of hépar and hépate to the organ would give 0.079833 and 0.005 at their maxima. Do not count the proper-name mineral water.'),
('es','hígado','not_full_proved','RAE hepático describes a relation to the liver, not the organ itself. Across six published lists the positive bare hepar observation is only 0.002806. Standard independent noun hígado is a different base.'),
('it','fegato','not_full_proved','Treccani distinguishes current fegato from èpa, an old literary word for belly or abdomen, not a modern direct anatomical liver noun. Epatico is an adjective or a patient, not the organ. No IPM of a homograph supplies a primary. https://www.treccani.it/vocabolario/epa/'),
('de','Leber; also technical Hepar','verify_primary_first','Duden documents independent Hepar as liver. It is not automatically absent because the five released ranks have no positive value. No time spent developing an associative German chain before this check. https://www.duden.de/rechtschreibung/Hepar'),
('ru','печень','verify_primary_first','RuWordNet 10197-N-123826 is the organ, 109619-N-123826 is meat. First check whether there is a qualifying independent гепар/гепат national noun. Do not activate Russian derivatives or infer zero from missing records.')]:
 c.execute('insert into national_derivative_gate values(?,?,?,?)',(f,l,st,note));c.execute('insert into r50_liver_country values(?,?,?,?)',(f,l,w,note))
for l,w,comp,url in [('en','hepatic','-ic','Oxford Advanced Learner, hepatic; https://www.oxfordlearnersdictionaries.com/definition/english/hepatic; PWN30:02740380-a'),('fr','hépatique','-ique','Académie française hépat(o)- https://www.dictionnaire-academie.fr/article/A9H0475; Académie de médecine, foie/segmentation hépatique https://academie-medecine.fr/le-dictionnaire/index.php?q=foie'),('es','hepático','-ico','https://dle.rae.es/hepático'),('it','epatico','-ico','https://www.treccani.it/vocabolario/epatico/')]:
 assert high(l,w)>0 and c.execute('select state from national_derivative_gate where family_id=? and lang=?',(f,l)).fetchone()==('not_full_proved',)
 c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w));model='r50:model:'+l+':hepat:'+comp;mid='r50:member:'+l+':'+w
 c.execute('insert into model values(?,?,?)',(model,f,l))
 c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,model,'R50:'+l+':'+w,'R50:'+l+':'+w+':relational-adjective',w,'печёночный, относящийся к печени',url,model,comp,json.dumps(['hēpat-',w],ensure_ascii=False)))
 c.execute('insert into r50_liver_member values(?,?,?)',(mid,l,url))
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(4,)
assert c.execute("select count(*) from membership_register where family=? and kind='primary'",(f,)).fetchone()==(0,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(64,)
for tab,n in [('current_boundary_eligible_family',140),('current_boundary_model',4078),('current_boundary_entry',8279),('confirmed_national_associative_entry',8227)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
