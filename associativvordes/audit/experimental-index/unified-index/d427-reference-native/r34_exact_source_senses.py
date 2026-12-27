"""python r34_exact_source_senses.py recovered-r33.sqlite r34-sense-pins.json recovered-r34.sqlite [wordnet.zip]"""
import sqlite3,pathlib,shutil,hashlib,sys,json,zipfile,ast,re,unicodedata
src,pinfile,dst=sys.argv[1:4];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='8fe39877b10c7d326d519a8f3c27fc5c1db8574ed10a2c6e7c1a12f4011b2016'
pins=json.load(open(pinfile));assert pins['zip_sha256']=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59'
if len(sys.argv)>4:
 z=sys.argv[4];assert hashlib.file_digest(open(z,'rb'),'sha256').hexdigest()==pins['zip_sha256'];seen={}
 for pos in ('noun','verb'):
  for line in zipfile.ZipFile(z).read('wordnet/data.'+pos).splitlines():
   key=line[:8].decode()+'-'+pos[0]
   if key not in pins['targets']:continue
   n=int(line.split()[3],16);seen[key]=[hashlib.sha256(line).hexdigest(),[x.decode() for x in line.split()[4:4+n*2:2]]]
 assert seen==pins['targets']
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on')
c.executescript("""
create table exact_target_semantic_source(target text primary key,wordnet_line_sha256 text not null,headwords text not null) without rowid;
create table r34_semantic_decision(target text primary key references exact_target_semantic_source,ref text,actual_scope text not null,verdict text not null,sources text not null) without rowid;
create table r34_national_semantics(target text references r34_semantic_decision,lang text,form text,D int,L int,passed_form int,positive_evidence int,primary key(target,lang)) without rowid;
""")
assert {x[0] for x in c.execute('select distinct target_synset from current_candidate_source_disposition')}==set(pins['targets'])
for t,(h,heads) in sorted(pins['targets'].items()):c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,h,json.dumps(heads,ensure_ascii=False)))
data=[
('05765415-n','simbol','symbol Symbol symbole símbolo simbolo символ','111111','Visible thing conventionally standing for an unseen notion; NOT the act of symbolizing. PWN example of an emblematic bird is decisive.','pass','https://dle.rae.es/símbolo; https://www.duden.de/rechtschreibung/Symbol; https://www.treccani.it/vocabolario/simbolo/'),
('06806469-n','simbol','symbol Symbol symbole símbolo simbolo символ','111111','Specifically a written or printed conventional sign. Not the broader visible emblem, though both are nouns.','retain','https://www.treccani.it/vocabolario/simbolo/; https://www.duden.de/rechtschreibung/Symbol; national lexical material R24'),
('06724559-n','paradoks','paradox Paradox paradoxe paradoja paradosso парадокс','101111','Logical assertion that contradicts itself. Italian technical paradosso del mentitore attests exactly the semantic example of the source; not a merely surprising fact. German not needed for this decision.','pass','https://www.treccani.it/enciclopedia/paradosso/; https://old.bigenc.ru/philosophy/text/1973439; national proof R24 for EN FR ES RU'),
('06319157-n','adverbio','adverb Adverb adverbe adverbio avverbio наречие','111111','Part of speech as a class, not an individual word token. National grammatical descriptions use the lemma as the class name.','pass','https://dictionary.cambridge.org/us/grammar/british-grammar/adverbs_2; https://grammis.ids-mannheim.de/systematische-grammatik/278; https://www.cnrtl.fr/definition/adverbe; https://dle.rae.es/adverbio; https://www.treccani.it/enciclopedia/avverbi_%28La-grammatica-italiana%29/'),
('06057539-n','anatomia','anatomy Anatomie anatomie anatomía anatomia анатомия','000000','Specifically the field studying animal structure. R24 instead checked the broader anatomy of organisms. The broad term and spelling are real; equivalence of the narrow field in five unqualified national words has not been demonstrated by the old observations.','reopen','PWN30:06057539-n; https://dle.rae.es/anatomía (living beings); https://www.duden.de/rechtschreibung/Anatomie; https://www.treccani.it/vocabolario/anatomia/'),
('06156752-n','historia','history Historie histoire historia storia история','000000','The body of knowledge about the past preserved in writing, not simply history as a scientific discipline. R24 nonacceptance remains; do not test the discipline in its place.','pending','PWN30:06156752-n'),
]
for t,f,words,bits,sc,v,url in data:
 c.execute('insert into r34_semantic_decision values(?,?,?,?,?)',(t,f,sc,v,url));positive=0
 for l,w,bit in zip('en de fr es it ru'.split(),words.split(),bits):
  d,L,ok=calc(f,w);c.execute('insert into r34_national_semantics values(?,?,?,?,?,?,?)',(t,l,w,d,L,ok,int(bit)));positive+=ok*int(bit)
 assert (positive>=5)==(v in ('pass','retain'))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r33_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when w.verdict='reopen' and p.latest_disposition='additional_target_route_resolved_in_R24' then 'individual_source_sense_review_outstanding' when w.verdict='pass' and p.latest_disposition='individual_source_sense_review_outstanding' then 'R34_pinned_target_reading_passes_internationalism' else p.latest_disposition end latest_disposition from r33_current_source_status p left join r34_semantic_decision w on w.target=p.target_synset""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(130,)
assert c.execute('select count(*) from exact_target_semantic_source').fetchone()==(138,)
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(135,)
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
