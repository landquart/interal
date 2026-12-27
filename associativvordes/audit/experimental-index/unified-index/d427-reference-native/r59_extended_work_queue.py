"""Reproducible conservative lookup planner over R22; no string-only etymological admissions."""
import sqlite3,pathlib,shutil,hashlib,sys,time
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='2259eb3137ce2dcbad5fddb39714d4759bf0c3c8b7cd7b7b6847a0ae9d75ea5c'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r59_accepted_exact_type3(disposition text primary key) without rowid;
create table r59_extended_queue(target text,origin_id int,lang text,source_form text,action text,decision text,primary key(target,origin_id)) without rowid;""")
c.executemany('insert into r59_accepted_exact_type3 values(?)',[(s,) for s in (
'R29_exact_target_passes_internationalism_not_new_associative_root','R31_exact_target_passes_internationalism_not_new_associative_root','R34_pinned_target_reading_passes_internationalism','R40_alternate_full_word_passes_exact_type3_target','R42_target_passed_type3_with_valid_alternate_or_documented_orthography','R45_whole_word_type3_for_exact_sense','R47_animal_covering_pore_passes_type3_not_the_stone_homonym','R56_exact_target_passes_five_country_complete_word_no_type2_chain_search','R58_type3_complete_propheta_diviner_no_chain')])
# Require precise target PLUS verified modern sense. For narrower source-specific closures require an actual source ID in addition.
c.executescript("""create temporary table prior as select * from current_candidate_source_disposition;
create index ip on prior(target_synset,donor_language,donor_form);
create temporary table protected_type3 as select target_synset, min(latest_disposition) disposition from prior join r59_accepted_exact_type3 on latest_disposition=r59_accepted_exact_type3.disposition group by target_synset;
create unique index ixpt on protected_type3(target_synset);
insert into r59_extended_queue select e.target_synset,e.origin_id,e.origin_language,e.origin_form,case when t.disposition is not null then 'exact_whole_word_type3_stop' when p.latest_disposition is not null then 'reuse_original_source_review_and_its_followups' else 'national_complete_word_and_primaries_first' end,coalesce(t.disposition,p.latest_disposition,'not_yet_reviewed') from r22_derivative_first e left join protected_type3 t on e.target_synset=t.target_synset left join prior p on p.target_synset=e.target_synset and p.donor_language=e.origin_language and p.donor_form=e.origin_form and exists(select 1 from json_each(p.source_ids) where cast(value as integer)=e.origin_id);
create index r59_group_target on r59_extended_queue(action,target);
create view r59_remaining_national_word_lookups as select target,count(*) original_source_ids,count(distinct lang||':'||source_form) source_spellings from r59_extended_queue where action='national_complete_word_and_primaries_first' group by target;""")
assert c.execute('select count(*) from r59_extended_queue').fetchone()==(6408,)
print('sourceIDs / pairs / exact scopes by action',c.execute("select action,count(*),count(distinct target||':'||lang||':'||source_form),count(distinct target) from r59_extended_queue group by action").fetchall())
print('reused',c.execute("select action,decision,count(*) from r59_extended_queue where action not like 'national%' group by 1,2").fetchall())
assert c.execute("select count(*) from (select distinct target,lang,source_form from r59_extended_queue)").fetchone()==(5866,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
