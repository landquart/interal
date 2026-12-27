"""python r45_hunt_ambition.py recovered-r44.sqlite d423-reference.sqlite r45-hunt-receipt.json r19-named-donors.json recovered-r45.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,math,re,unicodedata
src,ref,proof,seeds,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='802c7988fd99e7824df9c40028545891ddfd086e3f08c580db4034cc3578c58a'
r=json.load(open(proof));s=json.load(open(seeds));t='01143838-v';hits=[x for x in s['ordinary'] if (x['target_synset'],x['donor_form'])==(t,'captiāre')];assert len(hits)==1 and not any((x['target_synset'],x['donor_form'])==(t,'captiāre') for x in s['hybrid'])
actual=hits[0]['language_paths'];assert {k:v['row'] for k,v in actual.items()}==r['R19_original_branch'] and {v['derivative_synset'] for v in actual.values()}=={'10193026-n'}
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r45_hunt_pos_measure(language text,word text,pos text,source text,corpus_N int,frame_M int,sample_n int,positive_k int,ipm real,threshold real,pass_floor int,proof_json text,primary key(language,word,pos)) without rowid;
create table r45_hunt_national(language text primary key,word text,ruling text,source text) without rowid;
create table r45_whole_word_senses(target text references exact_target_semantic_source,language text,national_word text,D int,L int,matches int,source text,primary key(target,language)) without rowid;
create table r45_source_routes(target text references exact_target_semantic_source,donor text,ruling text,primary key(target,donor)) without rowid;""")
for x in r['rows']:
 n,k,M,N,th=[x[i] for i in ('n','k','M','N','threshold')];assert len(set(x['positive_indices']))==k and all(0<=i<n for i in x['positive_indices'])
 z=1.96;p=k/n;v=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*M*1e6/N;assert abs(v-x['min_scope_ipm'])<1e-10
 c.execute('insert into r45_hunt_pos_measure values(?,?,?,?,?,?,?,?,?,?,?,?)',(x['language'],x['lemma'],x['pos'],x['source_sha'],N,M,n,k,v,th,int(v>=th),json.dumps(x,ensure_ascii=False,sort_keys=True)))
data=[
('fr','chasse / chasser → chasseur','N and V clear conservative thresholds; chasse is a deverbal without an additional lexical suffix. The same visible national stem in the hunter derivative cannot be counted as a chain lacking full primary representation.','https://www.cnrtl.fr/etymologie/chasse; https://www.cnrtl.fr/etymologie/chasser; https://www.cnrtl.fr/definition/chasseur'),
('it','caccia / cacciare → cacciatore','N/V same local stem; both scope floors pass. No overt additional lexical suffix in caccia relative to cacciare; noun gender ending distinguished from cacciatore agent formative.','https://www.treccani.it/vocabolario/caccia/; https://www.treccani.it/vocabolario/cacciare/; https://www.treccani.it/enciclopedia/conversione_%28Enciclopedia-dell%27Italiano%29/'),
('es','caza / cazar → cazador','Same local stem obtains both a genuine action noun and a verb. Lower estimates from the intentionally incomplete Spanish corpus stratum do not decide whether the full N and V thresholds are attained. No absence or zero assigned.','https://dle.rae.es/caza; https://dle.rae.es/cazar; IE-CoR group 894, R38'),
('en','hunt / hunting; chase separately','English hunt has an independent history; do not infer qualifying N/V for chase from generic pursuit or IPM of hunt. Examine the actual hunting reading and derivatives if reviewing a new route.','https://www.collinsdictionary.com/dictionary/english/hunt; https://dictionary.cambridge.org/dictionary/english/hunt'),
('de','Jagd / jagen','R19 did not provide a German hunter-derivative for this Romance candidate, not a proof none exists.','R19 named-donor original evidence; PWN30/OMW/OdeNet 01143838-v'),
('ru','охота / охотиться','Independent usual words; R19 did not provide a Russian member with this candidate root.','R19 named-donor original evidence; RuWordNet/IDS R38')]
c.executemany('insert into r45_hunt_national values(?,?,?,?)',data)
c.execute('insert into r45_source_routes values(?,?,?)',(t,'captiāre','Reject the original three-country ordinary route only: both FR and IT are full-primary if these national stems are admitted; if their counterparts fail the form criterion, their derivatives sharing that counterpart also do not qualify. ES alone cannot establish three non-full territories. A future different ordinary or hybrid chain and normative form remain open, not declared absent.'))
for target in ('04836268-n','07484547-n'):
 words='ambition Ambition ambition ambición ambizione амбиция'.split();sources=['https://dictionary.cambridge.org/dictionary/learner-english/ambition','https://www.duden.de/rechtschreibung/Ambition','https://www.larousse.fr/dictionnaires/college/ambition/1350','https://dle.rae.es/ambición','https://www.treccani.it/vocabolario/ambizione/','R18 comparison; graphical test fails regardless of sense']
 for l,w,url in zip('en de fr es it ru'.split(),words,sources):
  d,L,v=calc('ambition',w);c.execute('insert into r45_whole_word_senses values(?,?,?,?,?,?,?)',(target,l,w,d,L,v,url))
 assert c.execute('select sum(matches) from r45_whole_word_senses where target=?',(target,)).fetchone()==(5,)
 c.execute('insert into r45_source_routes values(?,?,?)',(target,'ambiō','Whole national noun ambition: five national forms fit the same meaning and graphical constraints, separately for strong drive to achieve versus cherished aspiration. The historical verb to go around is not a second modern root for either meaning. Methodology p117 ambiti(on)osi is evidence for an existing word example, not an automatic ruling.'))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r44_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r45_source_routes a where (a.target,a.donor)=(p.target_synset,p.donor_form)) then case when p.target_synset='01143838-v' then 'R45_original_three_country_hunter_route_fails_ordinary_retain_separate_hybrid_review' else 'R45_whole_word_type3_for_exact_sense' end else p.latest_disposition end latest_disposition from r44_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(66,)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for tab,n in [('current_boundary_eligible_family',139),('current_boundary_model',4076),('current_boundary_entry',8273)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
