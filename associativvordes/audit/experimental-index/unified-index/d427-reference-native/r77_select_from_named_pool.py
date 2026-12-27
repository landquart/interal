"""python r77_select_from_named_pool.py R76.sqlite D423.sqlite r77-checked-ranks.json.gz R77.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,gzip,unicodedata,re
from r77_pectoral_profile import case,meta
from associative_candidate_selector import select
from associative_selector_native import admit,store_result
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='4027b0e5e98f50f1e6591a4495bf1ac3dd9b8928132426b997007f1450730289'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.loads(gzip.decompress(pathlib.Path(fn).read_bytes()));assert len(p['files'])==30
cs=case(p);t=cs['target'];info=meta(cs)
c.executescript("""create table selection_attested_source_boundary(origin_id int primary key,original_form text,base text,attested_morphology text,inventory_ref text,evidence text) without rowid;
create table r77_chest_word_checks(comparison_word text,lang text,national_word text,d int,len int,form int,sense_matches int,primary key(comparison_word,lang)) without rowid;""")
for oid,word,base,affix,proof in [
(906191,'pectorālis','pector-','-al','Oxford pectoral; Duden pektoral; pectus genitive pectoris, pectoralis adjective. The -or of pector- is not the Interal agent suffix.'),
(177463,'tortūra','tort-','-ur/a','Académie française https://www.dictionnaire-academie.fr/article/A9T1541 traces tortura to supine tortum of torquere. Nominal result noun with attested -ūra; original whole forms and readings retained.'),
(178530,'tormentum','torq-/tor-','-ment','Direct morphological analysis torqʷ- plus -mentum in https://accedacris.ulpgc.es/bitstream/10553/130250/1/La_tormenta_del_tormento.pdf#page=5 ; French Académie confirms torquere ancestry.'),
(141922,'φιλοσοφία','philosoph-/filosof-','-i/a','Greek abstract discipline vs person philosophos; -i/a science/abstract concept is in §80. Compare https://www.cnrtl.fr/etymologie/philosophie .'),
(616795,'φιλοσοφία','philosoph-/filosof-','-i/a','Distinct EtymDB ID retained, same confirmed Greek morphology for this disciplinary lexeme. Do not equate philosopher with the discipline.'),
(527739,'philosophie','philosoph-/filosof-','-i/a','Modern French abstract discipline in its own spelling, not a bare name of a person. https://www.cnrtl.fr/etymologie/philosophie .'),
(1159070,'philosophia','philosoph-/filosof-','-i/a','Latin philosophia borrowed as the whole discipline word. The regular abstract/disciplinary suffix corresponds to Interal §80. https://www.cnrtl.fr/etymologie/philosophie .')]:
 assert c.execute('select count(*) from candidate_selector_blind_named where origin_id=? and source_word=?',(oid,word)).fetchone()[0]>0
 c.execute('insert into selection_attested_source_boundary values(?,?,?,?,?,?)',(oid,word,base,affix,'Методология Интераля §§9, 80; продуктивный аффикс указан отдельно от подтверждения разбора.',proof))
 pol={'id':'r77:boundary:'+str(oid),'target':'documented source boundary only, not a proposed meaning','boundary':{'state':'proved_affixed','attested_segmentation':proof,'inventory_ref':'§9 and/or §80:'+affix}}
 assert select(pol)['status']=='not_an_independent_root';store_result(c,pol,select(pol))
for f in ('thorax','tórax','torace','торакс'):
 for l,w in zip(('en','de','fr','es','it','ru'),('thorax','Thorax','thorax','tórax','torace','торакс')):
  d,L,ok=calc(f,w);c.execute('insert into r77_chest_word_checks values(?,?,?,?,?,?,?)',(f,l,w,d,L,ok,1))
 assert c.execute("select sum(form*sense_matches) from r77_chest_word_checks where comparison_word=?",(f,)).fetchone()[0]<5
assert c.execute("select count(*) from candidate_selector_blind_named where target=? and origin_id=906191",(t,)).fetchone()==(1,)
if not c.execute('select 1 from exact_target_semantic_source where target=?',(t,)).fetchone():c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,p['target_pin'],json.dumps(['thorax','chest','pectus'])))
r,created=admit(c,cs,info);assert created and r['status']=='ordinary' and r['nonfull_with_derivative']==3;store_result(c,cs,r);c.execute('insert into candidate_selector_input_proof values(?,?)',(cs['id'],json.dumps({'case':cs,'metadata':info},sort_keys=True,ensure_ascii=False)))
assert c.execute("update r59_extended_queue set action='new_native_ordinary_candidate',decision='R77_pector_actual_chest_not_its_affixed_source' where origin_id=906191 and target=? and action='national_complete_word_and_primaries_first'",(t,)).rowcount==1
c.execute("update candidate_selector_blind_named set action='new_native_ordinary_candidate' where origin_id=906191 and target=?",(t,))
# A substantiated source boundary can be reused by its unique ID; DO NOT erase target-specific tasks.
c.execute("""create view candidate_selector_boundary_reuse as select w.origin_id,w.target,w.source_word,b.base,b.attested_morphology,w.action,'do_not_independently_resegment_this_source_for_every_target' workflow from candidate_selector_blind_named w join selection_attested_source_boundary b using(origin_id)""")
assert c.execute("select count(*) from candidate_selector_boundary_reuse").fetchone()==(31,)
assert c.execute("select count(*) from r59_remaining_national_word_lookups").fetchone()==(2857,)
assert dict(c.execute('select family_scope,count(*) from unified_index_family_catalog group by 1'))=={'owner_reference_140':140,'later_D423_owner':3,'additional_research':28}
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
