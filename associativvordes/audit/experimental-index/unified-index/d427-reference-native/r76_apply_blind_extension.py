"""python r76_apply_blind_extension.py R75.sqlite D423.sqlite r76-blind-gloss-pool.local.gz R76.sqlite"""
import ast,sqlite3,pathlib,shutil,hashlib,sys,json,gzip,unicodedata,re
from benchmark_named_gloss_extension import eval_v2
from associative_candidate_selector import select
from associative_selector_native import store_result
src,ref,pool,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='b0bf66388894818ea9b6b3cdedb496bd167459b6716a9934210869ec30e74d5b' and sha(pool)=='f35891600709023ac795b1eaab27b53a4d376e847aadd53dcde3ec8876010b6c'
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table selection_gloss_donor(origin_id int primary key,origin_language text,word text,english_gloss text,control_mask text,lookup_only int) without rowid;
create table selection_gloss_target(origin_id int references selection_gloss_donor,target text,primary key(origin_id,target)) without rowid;
create index selection_gloss_target_index on selection_gloss_target(target);
create table selection_gloss_holdout(family text primary key references family,strict_witness text,any_word int,prior_strict int) without rowid;
create table r76_pilot_conclusion(target text primary key,band text,original_ids text,decision text,scope_of_conclusion text) without rowid;
create table r76_six_country_checks(target text,lang text,national_word text,form_pass int,source_witness text,primary key(target,lang)) without rowid;""")
data=json.loads(gzip.decompress(pathlib.Path(pool).read_bytes()));assert data['named_origins']==14986 and len(data['retained_priority'])==1840
for i,l,w,g,ts,ev in data['retained_priority']:
 c.execute('insert into selection_gloss_donor values(?,?,?,?,?,1)',(i,l,w,g,','.join(sorted({v[0] for v in ev}))));c.executemany('insert into selection_gloss_target values(?,?)',[(i,t) for t in ts])
strict,anyw,ts,prior=eval_v2(src,pool)
for fid,old in prior.items():
 e=strict.get(fid);c.execute('insert into selection_gloss_holdout values(?,?,?,?)',(fid,json.dumps(e,ensure_ascii=False) if e else None,int(fid in anyw),int(old)))
assert c.execute('select count(*) from selection_gloss_holdout where strict_witness is not null or prior_strict').fetchone()==(35,)
# Fully resolved mid-band test: all five refer to extreme mental suffering, NOT simply physical torture, legal interrogation or its cause.
t='07496755-n';ls='en de fr es it ru'.split();ws='torture Tortur torture tortura tortura мука'.split()
descs=['PWN3 07496755-n explicitly assigns torture to the reading extreme mental distress, not its distinct infliction or physical-pain synsets.',
'University of Graz German lexical project https://wortschaetze.uni-graz.at/de/wortschaetze/wortschaetze-nach-themen/belegdatenbank-recht/t/tortur/ documents present psychological use, not only coercion; Duden separates Qual from literal torture https://www.duden.de/rechtschreibung/Tortur .',
'Larousse https://www.larousse.fr/dictionnaires/francais/torture/78580 explicitly distinguishes extreme moral suffering from its deliberate infliction, illustrated by waiting.',
'RAE student dictionary https://temporalweb.asale.org/diccionario-estudiante/tortura distinguishes severe mental grief (e.g. losing a child) from a person or thing causing it; independent DEM confirmation https://dem.colmex.mx/ver/tortura .',
'Treccani https://www.treccani.it/vocabolario/tortura/ sense 2 severe prolonged psychological suffering distinct from judicial torture/coercion.',
'Usual Russian мука/страдание does not match tortura; no vote needed.']
for l,w,note in zip(ls,ws,descs):
 _,_,ok=calc('tortura',w);c.execute('insert into r76_six_country_checks values(?,?,?,?,?)',(t,l,w,ok,note))
assert c.execute('select sum(form_pass) from r76_six_country_checks where target=?',(t,)).fetchone()==(5,)
ids=[r[0] for r in c.execute('select origin_id from r59_extended_queue where target=? order by 1',(t,))];assert ids==[26253,177463,177464,178530]
c.execute('insert into r76_pilot_conclusion values(?,?,?,?,?)',(t,'middle',json.dumps(ids),'type3_exact_meaning','Five complete words for this precise emotional experience. Not inferred for the adjacent act of torturing, nor for twisting. No A/Pe.'))
assert c.execute("update r59_extended_queue set action='exact_whole_word_type3_stop',decision='R76_stratified_middle_emotional_suffering' where target=? and action='national_complete_word_and_primaries_first'",(t,)).rowcount==4
c.execute("update candidate_selector_blind_named set action='exclude_known_type3' where target=?",(t,));c.execute("update candidate_selector_blind_reverse set action='exclude_known_type3' where target=?",(t,));c.execute("update r72_actual_sample_review set state='confirmed_type3',review=? where target=?",('R76 final: distinct sense of extreme psychological suffering passes EN, DE, FR, ES, IT; proofs r76_six_country_checks.',t))
case={'id':'r76:complete:'+t,'target':t,'earlier_type':{'type':3,'exact_scope_ref':'r76_six_country_checks:07496755-n, five national words'},'countries':{}};store_result(c,case,select(case))
# Fully adjudicated NEGATIVE on the actual low-band proposal, not a claim that no other future source can express disentangling.
t='01244593-n';row=c.execute("select origin_id,lexical_routes from r22_derivative_first where target_synset=? and origin_form='pectināre'",(t,)).fetchone();assert row[0]==906467
r=json.loads(row[1]);assert set(r)=={'es','fr','it'} and all(x['child_synset']=='00038365-v' and x['pointer']==[2,2,'+'] for x in r.values())
for l,w,d in [('en','disentanglement / comb','The original English derivational edge is specifically disentangle[3] → disentanglement[3]. English synonym comb[1] is NOT the source lexical item of the edge.'),
('de','Entwirrung / Kämmen','German untangling and grooming with a comb are distinguishable; R22 provided no specific German derivation for this proposed root. No German family dismissed just from a missing row.'),
('fr','démêler / peigner','The returned word peigner is the ordinary verb for applying a comb/ordering hair, not a French morphological derivative of its national source headword carrying a new formative. https://www.dictionnaire-academie.fr/article/A9P1218 .'),
('es','desenredo / peinar','RAE https://dle.rae.es/peinar explicitly traces the Spanish verb to pectināre and distinguishes untangling AND arranging HAIR from untangling as such. https://dle.rae.es/desenredo .'),
('it','districare / pettinare','Treccani https://www.treccani.it/vocabolario/pettinare/ traces the ordinary combing verb to the same Latin headword (from the comb). For actual untangling knots/threads cf. https://www.treccani.it/vocabolario/sbrogliare/ .'),
('ru','распутывание / расчёсывание','RuWordNet aligns распутывание with this target. It is not a borrowed pectin- noun. No Russian derivative was supplied by this route.')]:
 c.execute('insert into r76_six_country_checks values(?,?,?,?,?)',(t,l,w,None,d))
assert c.execute("select count(*) from r59_extended_queue where target='00256746-n' and origin_id=906467").fetchone()==(1,)
c.execute('insert into r76_pilot_conclusion values(?,?,?,?,?)',(t,'low','[906467]','reject_this_translated_pointer_as_three_derivatives','All three R22 witnesses translate COMB, with retained bare national verb forms of the comb family. None demonstrates that the English disentangle→disentanglement DERIVATION exists with that candidate in its own country. Preserve all exact cited etymologies and the existing separate combing job 00256746-n. This is a final rejection of THIS nomination, not a prohibition on different-sense derivatives or independent future roots.'))
assert c.execute("update r59_extended_queue set action='disproved_original_derivative_route',decision='R76_keep_combing_family_not_translated_English_edge' where target=? and origin_id=906467 and action='national_complete_word_and_primaries_first'",(t,)).rowcount==1
c.execute("update candidate_selector_blind_named set action='disproved_original_derivative_route' where target=? and origin_id=906467",(t,));c.execute("update r72_actual_sample_review set state='disproved_original_derivative_route',review=? where target=?",('R76 final for this precise nomination, retain actual comb-family job separately, no automatic rejection of the sense with another possible source.',t))
assert c.execute('select count(*) from r59_remaining_national_word_lookups').fetchone()==(2858,)
assert dict(c.execute('select family_scope,count(*) from unified_index_family_catalog group by 1'))=={'owner_reference_140':140,'later_D423_owner':3,'additional_research':27}
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
