"""Two exact R19 scopes with independent specialist + direct borrowing evidence. Neither a mere domain tag nor an earlier etymon alone is sufficient."""
import sqlite3,json,sys,hashlib,shutil,pathlib,ast,re,unicodedata
from associative_candidate_selector import select
from associative_selector_native import store_result
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'d','exec'))
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='d05ed5ea4423e0f49b12b95690397980d41018d9fdea69ca684679a37c2ad3f3' and not pathlib.Path(dst).exists()
cases=[
('03372029-n','pro','flaut',7100,'Flute/оркестровая поперечная флейта, только инструмент с боковым отверстием, не всякий свистковый или продольный инструмент.',
 'Académie française 9e édition, https://www.dictionnaire-academie.fr/article/A9F1087 expressly gives flûte traversière, also simply flûte, with a lateral embouchure in orchestral terminology. Exact physical/playing type independently agrees with PWN 03372029-n.',
 'Duden https://www.duden.de/rechtschreibung/Floete gives the borrowed Old Provençal → Old French → Middle High German instrumental name. RAE https://dle.rae.es/flauta and CNRTL/ATILF https://www.cnrtl.fr/etymologie/flûte independently document the transmission as a musical instrument name. This is the named item of the European instrumental convention; not a new implied bare verb meaning to play it, not recorder or flute glass.',
 ['flute','Flöte','flûte','flauta','flauto','флейта'],['flaut','flaute','flute','Flöte','flûte','flauta','flauto','флейта']),
('05218630-n','ar','مُومِيَاء',106258,'Мумия как забальзамированное, высушенное и обёрнутое для погребения тело; не каждое тело, не битум и не мать.',
 'Global Egyptian Museum https://www.globalegyptianmuseum.org/glossary.aspx?id=251 distinguishes the historic Egyptian funerary object and the Egyptian name used by Egyptians themselves from the later Arabic-origin technical/cultural designation.',
 'Treccani https://www.treccani.it/vocabolario/mummia/ independently records Arabic mūmiyya → Medieval Latin mummia, distinguishes embalming material/medicinal use from the cultural referent; Global Egyptian Museum documents the transfer to the corpse. FR national documentation https://www.cnrtl.fr/etymologie/momie . This independent lexicalization is not explained by an associative root meaning a generic corpse and is not the colloquial English homograph for mother.',
 ['mummy','Mumie','momie','momia','mummia','мумия'],['mumia','mummy','Mumie','momie','momia','mummia','мумия'])]
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));c.execute('create table selection_direct_cultural_designation(target text primary key,origin int,origin_language text,source_form text,precise_scope text,community_ref text,borrowing_ref text,complete_form_test text) without rowid')
for t,lg,w,oid,note,cref,bref,words,anchors in cases:
 previous=c.execute("select source_ids,latest_disposition from current_candidate_source_disposition where target_synset=? and donor_form=? and donor_language=?",(t,w,lg)).fetchone();assert json.loads(previous[0])==[oid] and previous[1]=='individual_source_sense_review_outstanding'
 counts={f:[calc(f,x)[2] for x in words] for f in anchors};assert max(map(sum,counts.values()))<5
 c.execute('insert into selection_direct_cultural_designation values(?,?,?,?,?,?,?,?)',(t,oid,lg,w,note,cref,bref,json.dumps([words,counts],ensure_ascii=False,sort_keys=True)))
 q={'id':'r90:type4:'+t,'target':t,'earlier_type':{'target':t,'type':4,'exact_scope_ref':note,'community_use_ref':cref,'usual_direct_borrowing_ref':bref}};rr=select(q);assert rr['status']=='earlier_type_4';store_result(c,q,rr)
 c.execute("update selection_alt_scope_queue set method_gate='stop_exact_previously_substantiated_type' where target=?",(t,));c.execute("update selection_expensive_work set work='exclude_exact_higher_type' where target=?",(t,))
 c.execute("update r59_extended_queue set action='exact_cultural_borrowing_type4_stop',decision='r90_verified_community_designation' where target=? and action='national_complete_word_and_primaries_first'",(t,))
v='current_candidate_source_disposition';before=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(before.replace(v,'r89_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from selection_direct_cultural_designation d where d.target=p.target_synset and d.source_form=p.donor_form and d.origin_language=p.donor_language) then 'R90_established_direct_community_designation' else p.latest_disposition end latest_disposition from r89_current_source_status p")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(9,)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('R19 9; sha',sha(dst))
