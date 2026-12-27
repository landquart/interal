"""python r36_native_routes.py recovered-r35.sqlite d423-reference.sqlite recovered-r36.sqlite [etymdb_links_info.csv]"""
import sqlite3,pathlib,shutil,hashlib,sys,json,unicodedata,re
src,ref,dst=sys.argv[1:4];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='a29295e149ca4dbe2d72f85a05ed7960e5f34fa6e9192e0ee9190846c3e4f445'
if len(sys.argv)>4:
 with open(sys.argv[4],'rb') as f:
  for i,b in enumerate(f,1):
   if i==538366:assert hashlib.sha256(b.rstrip(b'\r\n')).hexdigest()=='a6cf18a6b15835c70b102e15e87a84e4ab6ea83adf5e28131f2331f2002be51f';break
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r36_source_review(target text references exact_target_semantic_source,language text,donor text,disposition text,why text,source text,primary key(target,language,donor)) without rowid;
create table r36_preserved_reference(member text primary key,canonical_family text,word text,reference_receipt text) without rowid;
create table r36_shared_search_key(target text,language text,donor text,canonical text,source_ids text not null,reason text,primary key(target,language,donor)) without rowid;
""")
def add(t,l,d,v,why,url):
 assert c.execute("select 1 from current_candidate_source_disposition where (target_synset,donor_language,donor_form)=(?,?,?) and latest_disposition='individual_source_sense_review_outstanding'",(t,l,d)).fetchone()
 c.execute('insert into r36_source_review values(?,?,?,?,?,?)',(t,l,d,v,why,url))
for t,words in [('04076713-n',('monumentum','monēre')),('08600443-n',('monumentum','moneō','monēre'))]:
 for w in words:add(t,'la',w,'already_reference_mon_or_its_ment_derivative','Monumentum from moneo / monere (remind) through -mentum; -ment is an Interal lexical suffix (§80). Five national monument forms already in D423 mon. The French dictionary distinguishes a tomb (individual bare reading dated) and monument historique protected by the state. Do not copy generic memorial IPM into either specialised target.','https://cld.bbaw.de/lemma/lat/monumentum; https://www.dictionnaire-academie.fr/article/A9M2767')
for n in (7702,7710,7716,7724,7733,10963,10973,10994,11003,11009,11018,11024):
 m='et11:membership:'+str(n);folder,w=c.execute('select family,word from exemplar.history where id=?',(m,)).fetchone();c.execute('insert into r36_preserved_reference values(?,?,?,?)',(m,folder,w,'D423 immutable original ID and lexical form verified'))
add('11420831-n','la','spectrum','existing_spec_wave_spectrum_branch','The physical distribution of wave components, not political positions or a ghost. D423 spec already contains both unqualified spectrum/spectre/espectro/spettro and explicitly physical spectroscopy/spectroscopie/espectroscopía. No separate spectrum- family; no numerical sense frequency guessed.','PWN30:11420831-n; https://goldbook.iupac.org/terms/view/08291; D423:10963,10973,10994,11003,11009,11018,11024')
add('10140314-n','grc','κυβερνήτης','reject_specific_unsupported_full_agent_noun_inheritance_edge','All five candidate paths use EtymDB2 link 538366 inh 448324→45003, Latin gubernator to Greek kybernētēs. The Latin word is actually described as an agent noun on the supine of gubernare; the ancient Greek verb is relevant, not evidence that the whole Greek inflected noun was inherited into Latin. Do not delete the national governor words or R33 governing-base analysis.','https://www.dictionnaire-academie.fr/article/A9G1134; https://www.cnrtl.fr/etymologie/gouverneure; https://www.treccani.it/vocabolario/governatore_%28Sinonimi-e-Contrari%29/; EtymDB2 edge 538366 SHA256 a6cf18a6b15835c70b102e15e87a84e4ab6ea83adf5e28131f2331f2002be51f')
for t,w,url,why in [('05821246-n','exceptiō','https://www.dictionnaire-academie.fr/article/A9E3244','Excipere → exceptio. Dictionary separately attests what escapes the common rule and the action of excepting; the former is the target.'),
('04933544-n','constitutio','https://www.treccani.it/vocabolario/costituzione/','Constituere → constitutio. How a thing is constituted, not a political constitution; Treccani distinguishes that reading.'),
('04836268-n','ambitiō','https://www.dictionnaire-academie.fr/article/A9A1406','Ambire, supine ambitum → ambitio. Target ambition as drive for success. Modern French distinguishes that sense from a specific aspiration.'),
('07484547-n','ambitiō','https://www.dictionnaire-academie.fr/article/A9A1406','Same Latin action noun but here the target is an individual cherished aspiration. Do not transfer the strong-drive sense frequency.')]:
 add(t,'la',w,'affixed_source_noun_not_an_independent_root',why+' Interal §80 explicitly recognizes the process/result suffix -ion. Historical derivation attested independently, not inferred from the last letters. Keep national lexical evidence and any separately reviewable underlying base. No bare verb is admitted for a new target by this receipt.',url)
def short(w):return ''.join(x for x in unicodedata.normalize('NFD',w) if x not in ('\u0304','\u0306'))
for t,l,variant,base in [('00183505-n','la','voveo','voveō'),('05793554-n','grc','βᾰ́σῐς','βάσις'),('06156752-n','grc','ἱστορίᾱ','ἱστορία'),('06514093-n','grc','ἱστορίᾱ','ἱστορία'),('07155661-n','grc','δῐᾰ́λεκτος','διάλεκτος'),('14543231-n','la','minax','mināx')]:
 assert short(variant)==short(base)
 for w in (variant,base):
  row=c.execute("select source_ids,latest_disposition from current_candidate_source_disposition where (target_synset,donor_language,donor_form)=(?,?,?)",(t,l,w)).fetchone();assert row and row[1]=='individual_source_sense_review_outstanding'
  c.execute('insert into r36_shared_search_key values(?,?,?,?,?,?)',(t,l,w,base,row[0],'Same documented headword and grammatical form; only vowel-quantity typography differs. Keep original IDs and routes for subsequent separate sense verification. No independent lexical verdict claimed.'))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r35_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,coalesce('R36_'||w.disposition,p.latest_disposition) latest_disposition from r35_current_source_status p left join r36_source_review w on (w.target,w.language,w.donor)=(p.target_synset,p.donor_language,p.donor_form)""")
c.execute("""create view outstanding_shared_lookup_jobs as select p.target_synset,p.donor_language,coalesce(m.canonical,p.donor_form) search_form,count(*) preserved_source_directions from current_candidate_source_disposition p left join r36_shared_search_key m on (m.target,m.language,m.donor)=(p.target_synset,p.donor_language,p.donor_form) where p.latest_disposition='individual_source_sense_review_outstanding' group by 1,2,3""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(118,)
assert c.execute('select count(*),sum(preserved_source_directions) from outstanding_shared_lookup_jobs').fetchone()==(112,118)
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(136,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
