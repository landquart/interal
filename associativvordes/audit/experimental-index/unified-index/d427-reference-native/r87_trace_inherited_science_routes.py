"""Close a redundant nominated path only when ALL national witnesses and their source edges traverse the same documented intervening science formation. Keep other target senses completely separate."""
import sqlite3,json,sys,hashlib,shutil,pathlib
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='33f014c45634f3cc95e805cd629e73ac3c063131af4f87c174158165aed1f5b9' and not pathlib.Path(dst).exists()
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));t='06057539-n'
e={i:json.loads(r) for i,r in c.execute('select origin_id,lexical_routes from r22_derivative_first where target_synset=?',(t,))};assert set(e)>={89351,89352,89353} and set(e[89351])==set(e[89352])==set(e[89353])=={'en','fr','it'}
c.execute('create table selection_reused_science_path(target text,origin_id int,lang text,source_term_ids text,intervening_ids text,verified_edges text,scope_of_conclusion text,primary key(target,origin_id,lang)) without rowid')
for l in sorted(e[89353]):
 a,b,h=(e[i][l] for i in (89351,89352,89353))
 for k in ('child_synset','pointer','source_form_term_ids','national_slot'):assert a[k]==b[k]==h[k]
 assert h['etym_edges']==b['etym_edges']+[499310] and b['etym_edges']==a['etym_edges']+[492105]
 note='Each initial source word takes precisely the attested path through Latin anatomia < Greek -ia science formation. The earlier dissection noun is not an independent extra national word for the discipline: Treccani https://www.treccani.it/vocabolario/anatomia/; CNRTL/ATILF https://www.cnrtl.fr/etymologie/anatomie ; Duden https://www.duden.de/rechtschreibung/Anatomie. Interal explicitly gives -i/a for sciences. This rules out only charging this target to the older bare Greek word through these identical endpoints. Does not reject shifted derivatives as family members, or claim zootomy equals all animal anatomy.'
 c.execute('insert into selection_reused_science_path values(?,?,?,?,?,?,?)',(t,89353,l,json.dumps(h['source_form_term_ids']),'[89351,89352]',json.dumps(h['etym_edges']),note))
v='current_candidate_source_disposition';before=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(before.replace(v,'r86_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='06057539-n' and p.donor_language='grc' and p.donor_form='ἀνατομή' then 'R87_same_national_endpoints_via_recognized_science_formation_not_an_independent_bare_root_of_the_science' else p.latest_disposition end latest_disposition from r86_current_source_status p")
c.execute("update selection_expensive_work set work='same_descendant_paths_via_prior_science_formation' where target=? and origin_id=89353",(t,));c.execute("update candidate_selector_blind_named set action='reuse_same_intervening_science_route' where target=? and origin_id=89353",(t,))
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(11,)
# Genuine independent nomination in the cutting sense remains visible in the larger index.
assert c.execute("select count(*) from selection_gloss_target where origin_id=89353 and target='00387214-n'").fetchone()==(1,)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('R19 11; sha',sha(dst))
