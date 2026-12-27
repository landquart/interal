"""One R19 original meaning only, lineage of the explicitly religious word. Never classify every religion-related word as a borrowing."""
import sqlite3,sys,pathlib,shutil,hashlib,ast,re,unicodedata,json
from associative_candidate_selector import select
from associative_selector_native import store_result
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'d','exec'))
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='8f7b291d9bba873ca446d51b4f3e6f8711b9e012620ff1a5796dec07ce75a8fe' and not pathlib.Path(dst).exists()
t='10296832-n';srcs={
'en':('martyr','Princeton 3.0 10296832-n explicitly voluntary death rather than renounce one’s religion. Not ordinary sufferer or a different civil cause.'),
'de':('Märtyrer','Duden, https://www.duden.de/rechtschreibung/Maertyrer : Christian profession of faith and its specific Old High German national adaptation of the ecclesiastical Latin; the German -er is not a new spelling of a bare primary.'),
'fr':('martyr|martyre','CNRTL/ATILF https://www.cnrtl.fr/etymologie/martyre : successive medieval documentation of religious death versus later figurative sufferer, with Latin Christian route; Académie https://www.dictionnaire-academie.fr for primary religious use.'),
'es':('mártir','RAE https://dle.rae.es/mártir : the death in defence of religion and adoption of ecclesiastical/late Latin martyr from Greek μάρτυς.'),
'it':('martire','Treccani https://www.treccani.it/vocabolario/martire/ : ecclesiastical Latin; documented development from witnesses of the resurrection to those dying for their faith; modern non-Christian faith use distinct from figure of speech.'),
'ru':('мученик|мученица','RuWordNet compatible PWN30 target 10296832-n. Normal Russian religious word is not a Latin/Greek spelling; not a claim that the Cyrillic church name Мартир is a common noun.')}
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.execute('create table r86_exact_cultural_loan(target text,lang text,forms text,proof text,primary key(target,lang)) without rowid')
for l,(w,h) in srcs.items():c.execute('insert into r86_exact_cultural_loan values(?,?,?,?)',(t,l,w,h))
checks={w:{l:max(calc(w,k)[2] for k in ws.split('|')) for l,(ws,_) in srcs.items()} for w in ['martyr','martir','martire','martyre','Märtyrer','mártir']};assert all(sum(g.values())<5 for g in checks.values()),checks
p='R86: the ecclesiastical term for dying rather than renouncing a religion; recorded Greek witness → specialized Greek Christian use → ecclesiastical Latin martyr → direct religious borrowing/adaptation into modern national languages. No claim for bare Greek witness, for suffering, for political self-sacrifice or all religious terminology.'
ev={'type':4,'target':t,'exact_scope_ref':p,'community_use_ref':srcs['it'][1]+' '+srcs['es'][1],'usual_direct_borrowing_ref':srcs['de'][1]+' '+srcs['fr'][1]+' '+srcs['it'][1]};q={'id':'r86:ecclesiastical_loan:'+t,'target':t,'earlier_type':ev};r=select(q);assert r['status']=='earlier_type_4';store_result(c,q,r)
v='current_candidate_source_disposition';before=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(before.replace(v,'r85_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='10296832-n' and p.donor_language='la-ecc' and p.donor_form='martyr' then 'R86_verified_direct_religious_borrowing_type4' else p.latest_disposition end latest_disposition from r85_current_source_status p")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(12,)
c.execute("update selection_alt_scope_queue set method_gate='stop_exact_previously_substantiated_type' where target=?",(t,));c.execute("update selection_expensive_work set work='exclude_exact_higher_type' where target=?",(t,))
c.execute("update r59_extended_queue set action='exact_cultural_borrowing_type4_stop',decision='r86_ecclesiastical_lexicalization_not_bare_greek_witness' where target=? and action='national_complete_word_and_primaries_first'",(t,))
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('R19 12; sha',sha(dst))
