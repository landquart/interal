"""python r72_stratified_workload.py recovered-r71.sqlite d423-reference.sqlite r72-ext-scope-strata.json recovered-r72.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='8857eec940c4cd2d862ed048dd80f1b475988987b2221cd52242fe6d9562bfcf'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));p=json.load(open(fn));assert p['seed']=='R72:preset1:'
S=dict(p['ranks']);assert len(S)==2864 and set(S)=={r[0] for r in c.execute('select target from r59_remaining_national_word_lookups')}
c.executescript("""create table r72_snapshot_strata(target text primary key,observed_agreement int,band text,rnd_sha text,within_band int) without rowid;
create table r72_actual_sample_review(target text primary key references r72_snapshot_strata,state text,review text) without rowid;
create table r72_whole_word_sample(target text,l text,comparison_word text,national_word text,d int,len int,form int,sense_vote int,primary key(target,l)) without rowid;""")
for band,lo,hi,N in [('low',0,2,1976),('middle',3,4,823),('high',5,6,65)]:
 L=sorted((hashlib.sha256((p['seed']+t).encode()).hexdigest(),t) for t,n in S.items() if lo<=n<=hi);assert len(L)==N
 c.executemany('insert into r72_snapshot_strata values(?,?,?,?,?)',[(t,S[t],band,h,i+1) for i,(h,t) in enumerate(L)])
cases=[
('06470073-n','document','document Dokument document documento documento документ','Writing recording information, especially officially. National forms are nouns for records, not document as a verb, or physical evidence regardless of writing. PWN+national dictionaries; https://dictionnaire.lerobert.com/definition/document'),
('09815790-n','assistant','assistant Assistent assistant asistente assistente ассистент','A human helper, not a software wizard or Spanish spectator: El Colegio de México, sense 2 https://dem.colmex.mx/ver/asistente, plus the mapped real humans in other national dictionaries.'),
('03743902-n','monument','monument Monument monument monumento monumento монумент','Structure made to commemorate a person/event, not any impressive structure. Duden equates Monument with Denkmal for this precise meaning: https://www.duden.de/rechtschreibung/Denkmal .'),
('09817816-n','astrologo','astrologer Astrologe astrologue astrólogo astrologo астролог','Person casting horoscopes/predicting by celestial positions, not an astronomer. Proper specialist definition https://www.treccani.it/vocabolario/astrologo/ and https://dle.rae.es/astrólogo .')]
for t,f,words,note in cases:
 for l,w in zip('en de fr es it ru'.split(),words.split()):
  d,L,ok=calc(f,w);c.execute('insert into r72_whole_word_sample values(?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,ok))
 n=c.execute('select sum(sense_vote) from r72_whole_word_sample where target=?',(t,)).fetchone()[0]
 if n<5:
  assert t=='09817816-n';f='Astrologe';c.execute('delete from r72_whole_word_sample where target=?',(t,))
  for l,w in zip('en de fr es it ru'.split(),words.split()):
   d,L,ok=calc(f,w);c.execute('insert into r72_whole_word_sample values(?,?,?,?,?,?,?,?)',(t,l,f,w,d,L,ok,ok))
  assert c.execute('select sum(sense_vote) from r72_whole_word_sample where target=?',(t,)).fetchone()[0]>=5
 c.execute('insert into r72_actual_sample_review values(?,?,?)',(t,'confirmed_type3',note));assert c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='R72_stratified_sample_exact_word' where action='national_complete_word_and_primaries_first' and target=?",(t,)).rowcount>0
probes=[
('00378664-v','scope_gate','Destruction by fire, not simply being hot/on fire. Old Latin focus (hearth) does not by itself prove a bare modern verb with this exact destructive result. Do not silently drop related derivatives for other meanings.'),
('01244593-n','scope_gate','Undoing a tangle as such, not merely combing hair. Confirm independent modern root boundary for the pectināre/comb route and first establish country primary coverage.'),
('07375405-n','scope_gate','Event of blending thoroughly; Spanish aleación may denote the alloy product/method; Italian mescolanza can also be the result. Distinguish event from a material.'),
('05006898-n','scope_gate','Biological reproductive distinction. Do not equate English sex with Russian секс or German Sex solely on graphic likeness; German Geschlecht and Russian пол are national equivalents.'),
('09610660-n','scope_gate','Generic someone who communicates; French Larousse communicateur is effective or professional, and the OQLF exact same spelling in one psychology entry is a deceased spirit in contact via medium. Neither is sufficient to prove that every communicator is equivalent. https://www.larousse.fr/dictionnaires/francais/communicant/17559 ; https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/8877215/communicateur'),
('07496755-n','scope_gate','Extreme mental distress only, not physically torturing someone or an act of torture. Check the three historical IDs together before national chains.'),
('00786816-v','scope_gate','Question someone closely. Passing an exam or examining an object medically is not automatically equivalent. Compare national verb test before derivative search.'),
('10165448-n','scope_gate','Attentive listener; auditors, financial examiners, medical auscultation and verb to hear are not unconditionally this person. Keep proven kinship for its proper family.'),
('00071178-v','scope_gate','Subject to torture is a verb, not the noun for psychological suffering (distinct 07496755-n). Do not bulk-combine targets sharing old donors.'),
('14482620-n','scope_gate','Inherent potential for coming into being. Noun required: FR Académie potential resources/power and technical electric potential cannot be substituted without sense verification. An adjective meaning merely possible does not qualify. https://www.dictionnaire-academie.fr/article/A9P3676')]
for t,st,detail in probes:c.execute('insert into r72_actual_sample_review values(?,?,?)',(t,st,detail))
fifth=c.execute("select target from r72_snapshot_strata where band='middle' and within_band=5").fetchone()[0];c.execute('insert into r72_actual_sample_review values(?,?,?)',(fifth,'scope_gate','Philosopher as a person, not philosophy as a discipline. -i/a science is an Interal lexical suffix. Test real national words and allowed spellings, do not mix proof for the discipline with that for the professional.'))
assert not c.execute('select 1 from r72_actual_sample_review r join r72_snapshot_strata s using(target) where within_band>5').fetchone()
assert c.execute('select count(*) from r72_actual_sample_review').fetchone()==(15,)
assert c.execute("select count(*) from r59_remaining_national_word_lookups").fetchone()==(2860,)
for tab,n in [('current_boundary_eligible_family',143),('current_boundary_model',4090),('current_boundary_entry',8291)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
