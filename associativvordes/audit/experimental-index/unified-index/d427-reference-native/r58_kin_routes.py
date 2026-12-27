"""Reproduce: python r58_kin_routes.py recovered-r57.sqlite d423-reference.sqlite r58-proof.json recovered-r58.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re,math
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='05df3da081f8376f868396681b4d3c3805591f0a4394cf457d2bd045268c0381'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.load(open(fn));c.executescript("""create table r58_routes(target text,l text,form text,result text,evidence text,primary key(target,l,form)) without rowid;
create table r58_prophet_national(l text primary key,word text,d int,len int,vote int,source text) without rowid;
create table r58_syllabe_scope(target text,l text,word text,status text,evidence text,primary key(target,l)) without rowid;""")
def add(t,l,w,s,proof):
 assert c.execute("select latest_disposition from current_candidate_source_disposition where target_synset=? and donor_language=? and donor_form=?",(t,l,w)).fetchone()==('individual_source_sense_review_outstanding',)
 c.execute('insert into r58_routes values(?,?,?,?,?)',(t,l,w,s,proof))
for l,w,ref in zip('en de fr es it ru'.split(),'prophet Prophet prophète profeta profeta пророк'.split(),p['prophet_sources']):
 d,L,ok=calc('propheta',w);c.execute('insert into r58_prophet_national values(?,?,?,?,?,?)',(l,w,d,L,ok,ref))
assert c.execute('select sum(vote) from r58_prophet_national').fetchone()==(5,)
for l,w in [('grc','προφήτης'),('la','prophēta')]:add('10483530-n',l,w,'R58_type3_complete_propheta_diviner_no_chain','5 verified modern national witnesses for prediction/divining, not R29 messenger-of-God scope.')
for t in ('06740402-n','07326557-n'):add(t,'itc-ola','caussa','R58_same_old_spelling_keep_separate_modern_scope','EtymDB row 676538 inh 29796→160234; Georges https://www.lateinlex.de/?call=ShowArticle&id=1842&latein=causa ; caussa old spelling of causa. The modern cases justification and causation are NOT combined.')
for w,row in [('μάρτυρ',65153),('μάρτυς',65154)]:add('10296832-n','grc',w,'R58_same_greek_headword_keep_single_martyr_scope',f'EtymDB row {row}; Ecclesiastical Latin martyr 19650 directly related to both Greek labels. LSJ nominative/genitive and religious use: https://biblija.net/grsko-angleski-slovar/martys . Modern exact national martyr scope remains under Latin martyr.')
add('06304671-n','grc','συλλαβή','R58_same_syllable_borrowing_keep_one_modern_scope','EtymDB row 265704 inh 416263→182968. https://biblija.net/grsko-angleski-slovar/syllabe ; keep Latin syllaba route under review.')
assert c.execute("select id from exemplar.family where id='et11:family:pon'").fetchone()
for l,w in [('it','posta'),('it','posto'),('la','postus')]:add('06264398-n',l,w,'R58_historical_postal_path_not_three_new_candidate_roots','EtymDB 457485 der 157928→163376, 470363 inh 163376→123496. Italian postal loan: substantivized participle of porre, relay/relay place→postal service https://www.cnrtl.fr/etymologie/poste ; AHD post (mail), https://www.ahdictionary.com/word/search.html?q=post . Existing pon family has posit- members. Does not assign postal service to bare pon, merge homonyms or classify national postal words. Follow up modern complete-word status.')
q=p['fr_syllabe'];n=q['n'];v=len(q['positive'])/n;z=1.96;low=q['M']*(v+z*z/(2*n)-z*math.sqrt(v*(1-v)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/q['N'];assert low>=3
c.execute('insert into r58_syllabe_scope values(?,?,?,?,?)',('06304671-n','fr','syllabe','N_threshold_confirmed_no_FR_derivative_search',json.dumps(dict(q,lower=low),sort_keys=True)))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r57_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,coalesce(x.result,p.latest_disposition) latest_disposition from r57_current_source_status p left join r58_routes x on (x.target,x.l,x.form)=(p.target_synset,p.donor_language,p.donor_form)")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(22,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('FR syllabe conservative lower',low,'SHA256',sha(dst))
