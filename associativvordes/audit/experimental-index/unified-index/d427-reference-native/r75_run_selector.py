"""python r75_run_selector.py R74.sqlite D423.sqlite r75-blind-pool.local.gz r75-checked-ranks.json.gz R75.sqlite.
First regenerate the blind intermediate with generate_associative_proposals.py from WordNet3, EtymDB and independent full R22.
"""
import sqlite3,json,gzip,pathlib,shutil,hashlib,sys,time,collections
from associative_candidate_selector import select,LANGS
from associative_selector_native import oldcase,store_result,admit
from benchmark_associative_discovery import evaluate
from r75_ear_profile import build,get
src,ref,blind,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='069377120fccd4732b99c5f676194481af95599ff892be1957058debbabe3de1' and sha(blind)=='b741e4e95df553ba6989e22cac1e811949921c2fafba1332c19066965ae0c4e9'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table candidate_selector_result(candidate text primary key,target text not null,result text not null,full int,nonfull_with_derivative int,primary_unknown int,nonfull_derivative_check int) without rowid;
create table candidate_selector_country(candidate text references candidate_selector_result,lang text,state text,primary_pos_trace text,primary key(candidate,lang)) without rowid;
create table candidate_selector_next_action(candidate text references candidate_selector_result,lang text,job text,primary key(candidate,lang,job)) without rowid;
create table candidate_selector_blind_named(target text,origin_id int,source_lang text,source_word text,action text,source_evidence text,primary key(target,origin_id)) without rowid;
create table candidate_selector_blind_reverse(target text,child text,en_lemma text,target_word text,child_number int,target_number int,action text,primary key(target,child,child_number,target_number)) without rowid;
create table candidate_selector_reference_holdout(family text primary key references family,root text,gold_targets text,witness_any text,witness_strict text,from_named text,from_reverse text,gold_target_in_pool int) without rowid;
create table candidate_selector_input_proof(candidate text primary key,json_proof text not null) without rowid;""")
G=json.loads(gzip.decompress(pathlib.Path(blind).read_bytes()));prior={(t,i):act for t,i,act in c.execute('select target,origin_id,action from r59_extended_queue')};assert len(prior)==6408
for t,i,l,w,ev in G['named']:
 old=prior[t,i]
 # Exact historical outcomes and higher-priority complete forms share one upstream check, never transferred across meanings.
 action={'exact_whole_word_type3_stop':'exclude_known_type3','reuse_original_source_review_and_its_followups':'reuse_exact_source_and_scope','national_complete_word_and_primaries_first':'check_complete_word_and_original_root_boundary'}[old]
 c.execute('insert into candidate_selector_blind_named values(?,?,?,?,?,?)',(t,i,l,w,action,json.dumps(ev,ensure_ascii=False,separators=(',',':'))))
known3={t for t,i in prior if prior[t,i]=='exact_whole_word_type3_stop'}
for t,sy,w,tw,ci,ti in G['reverse']:
 c.execute('insert into candidate_selector_blind_reverse values(?,?,?,?,?,?,?)',(t,sy,w,tw,ci,ti,'exclude_known_type3' if t in known3 else 'verify_candidate_base_and_target_before_national_derivation'))
c.executescript("""create view candidate_selector_shared_target_queue as select target,count(*) open_origin_ids,'lookup_exact_sense_national_primary_once_regardless_of_historical_donor_count' next_check from candidate_selector_blind_named where action='check_complete_word_and_original_root_boundary' group by target;
create view candidate_selector_shared_boundary_queue as select origin_id,source_lang,source_word,count(distinct target) distinct_readings from candidate_selector_blind_named where action='check_complete_word_and_original_root_boundary' group by origin_id,source_lang,source_word;
create view candidate_selector_profiles as select r.* from candidate_selector_result r where r.result in ('ordinary','hybrid');""")
judged=evaluate(src,blind)
for x in judged:
 dump=lambda k:json.dumps(x[k],ensure_ascii=False,sort_keys=True) if x[k] is not None else None
 c.execute('insert into candidate_selector_reference_holdout values(?,?,?,?,?,?,?,?)',(x['family'],x['root'],dump('gold_sources'),dump('witness_any'),dump('strict'),dump('from_r22'),dump('from_reverse'),int(x['gold_target_present_in_pool'])))
assert len(judged)==140 and sum(bool(x['strict']) for x in judged)==18
for fid,w,meaning in c.execute('select id,form,target from current_boundary_eligible_family').fetchall():
 case=oldcase(c,fid,w,meaning);r=select(case);store_result(c,case,r)
# Real negative tests: pre-established whole-word types; no derivative collected by the classifier.
for fid,root,kind,source in c.execute("select family_id,canonical_root,method_type,source from documented_lexical_route where method_type in ('type1','type3')").fetchall():
 if c.execute('select 1 from candidate_selector_result where candidate=?',(fid,)).fetchone():continue
 case={'id':fid,'target':root,'earlier_type':{'type':int(kind[-1]),'exact_scope_ref':source},'countries':{}};r=select(case);assert r['status']=='earlier_type_'+kind[-1] and not r['actions'];store_result(c,case,r)
p=get(proof);case=build(p);fid,t=case['id'],case['target']
assert c.execute("select count(*) from candidate_selector_blind_named where target=?",(t,)).fetchone()==(0,)
assert c.execute("select en_lemma,target_word from candidate_selector_blind_reverse where target=? and child='02979028-a' and child_number=1 and target_number=1",(t,)).fetchone()==('otic','ear')
if not c.execute('select 1 from exact_target_semantic_source where target=?',(t,)).fetchone():c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,p['wordnet_target_sha'],json.dumps(['ear'])))
info=dict(form='ot',meaning='ухо как орган слуха и равновесия, а не только наружная ушная раковина',scope_proof=case['boundary']['proof'],root_source='Brockhaus oto (Greek ous / ōtós); Le Robert, RAE, Treccani, Oxford; national ear disease alone is NOT international whole word for ear.',discovery_proof='Independent lexical reverse PWN3 02979028-a:otic[1]→05320899-n:ear[1]. R22 had no original route for this noun; the other pointer auricular[2]→auricle denotes only the outer ear and is not substituted.',entries={})
for l,ds in case['countries'].items():
 for d in ds.get('derivatives',[]):
  w=d['id'].rsplit(':',1)[-1];info['entries'][d['id']]=dict(word=w,lexeme='R75:'+l+':'+w,sense='R75:'+l+':'+w+':inflammation_of_ear',gloss='воспаление уха',model='ot- + -ite/-itis',chain=['Greek ous / stem ōt-',w])
r,created=admit(c,case,info);assert created and r['status']=='ordinary' and r['nonfull_with_derivative']==3;store_result(c,case,r);c.execute('insert into candidate_selector_input_proof values(?,?)',(fid,json.dumps({'case':case,'metadata':info},sort_keys=True,ensure_ascii=False)))
assert c.execute("select count(*) from candidate_selector_result r join reference140_family f on f.native_family=r.candidate").fetchone()==(140,)
assert c.execute("select count(*) from candidate_selector_country where candidate=? and state='nonfull_with_derivative'",(fid,)).fetchone()==(3,)
assert not c.execute("select 1 from candidate_selector_next_action j join candidate_selector_country k using(candidate,lang) where job='verify_national_derivatives' and k.state!='nonfull_needs_derivative' limit 1").fetchone()
for tab,n in [('current_boundary_eligible_family',170),('current_boundary_model',4928),('current_boundary_entry',9888)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
assert dict(c.execute('select family_scope,count(*) from unified_index_family_catalog group by 1'))=={'owner_reference_140':140,'later_D423_owner':3,'additional_research':27}
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
summary={'result_counts':dict(c.execute('select result,count(*) from candidate_selector_result group by 1')),'reference_class_counts':dict(c.execute('select r.result,count(*) from candidate_selector_result r join reference140_family f on f.native_family=r.candidate group by 1')),'named_routes':len(G['named']),'reverse_routes':len(G['reverse']),'source_jobs':c.execute('select count(*) from candidate_selector_shared_boundary_queue').fetchone()[0],'target_jobs':c.execute('select count(*) from candidate_selector_shared_target_queue').fetchone()[0],'verified_native_positive':[list(q) for q in c.execute('select f.form,r.result,r.full,r.nonfull_with_derivative from candidate_selector_profiles r join family f on f.id=r.candidate order by 1')],'holdout':{k:sum(bool(x[k]) for x in judged) for k in ('gold_sources','witness_any','strict','from_r22','from_reverse','gold_target_present_in_pool')}}
pathlib.Path('r75-selector-summary.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n');c.commit();c.close();print(summary);print('SHA256',sha(dst))
