"""python r43_source_paths.py recovered-r42.sqlite d423-reference.sqlite r19-named-donors.json recovered-r43.sqlite"""
import hashlib,json,pathlib,shutil,sqlite3,sys
src,ref,seeds,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(src)=='37cf0ebb03aee21826d44ca1d0c97a6855446c94a8f5a3c7a5979fbe1eb4009b'
a=json.load(open(seeds));cs=[x for x in a['ordinary'] if x['target_synset']=='07601809-n' and x['donor_form']=='caramelo'];assert len(cs)==3
assert not any(x['target_synset']=='07601809-n' and x['donor_form']=='caramelo' for x in a['hybrid'])
rows={'en':14316,'fr':1687,'es':8640,'it':41649}
for x in cs:assert set(x['language_paths'])==set(rows) and all(v['derivative_synset']=='00114291-v' and v['row']==rows[k] and v['role']=='parent' for k,v in x['language_paths'].items())
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r43_adjacent_sense_route(target text references exact_target_semantic_source,language text,donor text,routing text,reference text,primary key(target,language,donor)) without rowid;
create table r43_retained_lexical_task(target text primary key references exact_target_semantic_source,work text) without rowid;
create table r43_same_observation(lang text primary key,morphynet_line int,pair text,pwn_daughter text,other_noun text) without rowid;""")
cases=[
('14543231-n',[('la','minax'),('la','mināx'),('la-vul','minācia')],'adjective of disposition and its derivative; not the undivided root','§81 p111 -ac/i; https://alatius.com/ls/index.php?l=minax; https://www.treccani.it/vocabolario/minaccia/','Keep minor/minārī (the verb, NOT the comparative) under review. Existing p84 minu (min) means less; no replacement men- is approved here. Confirm danger-source noun independently of the act of threatening.'),
('07601809-n',[(x['donor_language'],'caramelo') for x in cs],'original four-language witness caramelize does not establish a dairy-candy derivative','PWN30:00114291-v links BOTH 07595180-n and 07601809-n; https://dictionary.cambridge.org/dictionary/english/caramelize; https://ahdictionary.com/word/search.html?q=caramel','The real confection word caramel remains an independent research target; find a national derivative specifically of the chewy sweet or attest scoped national primary words, not just burned sugar.'),
('06304671-n',[('grc','λαμβάνω'),('grc','συλλαμβάνω')],'remote take/gather verbs not additional roots attested for syllable','https://www.treccani.it/vocabolario/sillaba_%28Sinonimi-e-Contrari%29/','Keep Greek συλλαβή, the linguistic noun, for separate assessment. No productive Interal morpheme is posited from Greek spelling.'),
('08248157-n',[('grc','ὀρχέομαι'),('grc','ὀρχοῦμαι')],'historical dance verb, contracted and uncontracted; neither attests an independent modern family for instrumentalists','https://www.dictionnaire-academie.fr/article/A9O0651','Keep ὀρχήστρα as the historical noun; check the modern sense including strings before applying whole-word comparison.'),
('02388403-v',[('la','educāre')],'established educ-; refined taste is a real additional national use, not a second candidate root','§73 pp101–102; https://www.treccani.it/vocabolario/educare/; https://dle.rae.es/educar','Keep the sensory/judgment use distinct from ordinary schooling; no frequency of schooling is transferred.')]
for t,pairs,decision,evidence,work in cases:
 c.execute('insert into r43_retained_lexical_task values(?,?)',(t,work))
 for l,w in pairs:
  assert c.execute("select 1 from current_candidate_source_disposition where target_synset=? and donor_language=? and donor_form=? and latest_disposition='individual_source_sense_review_outstanding'",(t,l,w)).fetchone()
  c.execute('insert into r43_adjacent_sense_route values(?,?,?,?,?)',(t,l,w,decision,evidence))
for l,pair in {'en':'caramel → caramelize','fr':'caramel → caraméliser','es':'caramelo → caramelizar','it':'caramello → caramellare'}.items():c.execute('insert into r43_same_observation values(?,?,?,?,?)',(l,rows[l],pair,'00114291-v','07595180-n'))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r42_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r43_adjacent_sense_route a where (a.target,a.language,a.donor)=(p.target_synset,p.donor_language,p.donor_form)) then 'R43_specific_source_route_reviewed_and_retained_separately' else p.latest_disposition end latest_disposition from r42_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(69,)
print('shared lookup jobs',c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()[0])
for tab,n in [('current_boundary_eligible_family',139),('current_boundary_model',4076),('current_boundary_entry',8273)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
