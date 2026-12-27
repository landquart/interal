"""Withdraw an erroneous root admission, without erasing any lexical result or changing the approved reference.
Replays only R26 -> corrected R27, with exact record/card identities and data retention checks.
"""
import sqlite3,json,hashlib,sys,pathlib,shutil
BASE='8482042cd4f1373f755985e0ea6c87c139ca2ebe5b71ada3fa8e5d1dc40f7aae'
F='candidate:la:alimentum:PWN30:07570720-n'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(source,out):
 assert sha(source)==BASE and not pathlib.Path(out).exists()
 with open(source,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r27_root_boundary_review(donor text,target_synset text,proposed_span text,source_analysis text,known_interal_affix text,status text not null,reason text,retained_evidence text not null,primary key(donor,target_synset,proposed_span)) without rowid')
 def allq(query,*args):return [dict(x) for x in d.execute(query,args)]
 d.row_factory=sqlite3.Row
 archive={'family':allq('select * from family where id=?',F),'research_card':allq('select * from r25_candidate_family where family=?',F),'national_decisions':allq('select * from r25_family_national_status where family=? order by language',F),'models':allq('select * from model where family=? order by id',F),'member_entries':allq('select e.* from entry e join model m on e.model=m.id where m.family=? order by e.id',F),'marked_primaries':allq('select * from history where family=? order by id',F),'assigned_primary_scopes':allq('select * from primary_operand_scope where family=? order by member',F),'frequency_receipts':allq('select * from recovery_primary_receipt where family=? order by member',F)}
 assert [len(archive[k]) for k in ('family','research_card','national_decisions','models','member_entries','marked_primaries','assigned_primary_scopes','frequency_receipts')]==[1,1,6,3,3,3,3,3]
 note={'word_level_evidence_still_valid':'the counted EN/DE/RU adjective readings, exclusion of financial senses and FR/ES/IT food-noun frequency observations; statuses primary/model were conditional on the wrong whole-span assumption and are not active','not_new_root':'al(i)- must not be assigned the food/nourishment sense by subtraction. A candidate for the feeding verb would require its own bound, meaning and search.','interal_rule':'methodology p.110–111, §80: -ment is a noun-forming suffix naming the result of an action. p.27: historical status alone neither authorizes nor automatically excludes primary words; the root to which the test is relative must already be justified.','primary_sources':['https://cld.bbaw.de/lemma/lat/alimentum','https://cld.bbaw.de/lemma/lat/alo','https://www.degruyterbrill.com/document/doi/10.1515/9783110784695-004/pdf?licenseType=open-access#page=37'],'criterion':'Attested formation plus a matching productive Interal formative triggers reanalysis; a word simply ending in the same letters is not automatically rejected; an explicitly stipulated unanalyzed loan requires independent evidence, not an outcome of the frequency test.'}
 d.execute('insert into r27_root_boundary_review values(?,?,?,?,?,?,?,?)',('alimentum','07570720-n','aliment-','Latin alimentum is a derivative of alō/alere, with deverbal -mentum; aliment- is the nominal stem after dropping the inflection, not a demonstrated indivisible Interal root','-ment (§80)','withdraw_independent_root_and_all_conditional_membership_roles',json.dumps(note,ensure_ascii=False,sort_keys=True),json.dumps(archive,ensure_ascii=False,sort_keys=True)))
 d.execute('delete from r25_family_national_status where family=?',(F,));d.execute('delete from r25_candidate_family where family=?',(F,));d.execute('delete from recovery_primary_receipt where family=?',(F,));d.execute('delete from primary_operand_scope where family=?',(F,));d.execute('delete from history where family=?',(F,));d.execute('delete from entry where model in (select id from model where family=?)',(F,));d.execute('delete from model where family=?',(F,));d.execute('delete from family where id=?',(F,))
 # Fix even a consumer using R26's public view: do not leave a stale active admission.
 sql=d.execute("select sql from sqlite_master where name='r26_current_source_status'").fetchone()[0];assert sql.count('six_language_potential_ordinary_profile_in_native_family')==1
 d.execute('drop view r26_current_source_status');d.execute(sql.replace('six_language_potential_ordinary_profile_in_native_family','withdrawn_whole_root_boundary_keep_lexical_evidence_R27'))
 d.execute('create view current_candidate_source_disposition as select * from r26_current_source_status')
 d.execute("""create view r27_retained_nonmember_lexical_evidence as select b.donor,b.target_synset,j.key kind,json_extract(j.value,'$.id') old_local_id,j.value evidence from r27_root_boundary_review b,json_each(b.retained_evidence,'$.marked_primaries') j union all select b.donor,b.target_synset,'derivative',json_extract(j.value,'$.id'),j.value from r27_root_boundary_review b,json_each(b.retained_evidence,'$.member_entries') j""")
 assert [d.execute('select count(*) from '+t).fetchone()[0] for t in ('family','model','entry')]==[138,4082,8280]
 assert d.execute("select count(*) from membership_register where kind='primary'").fetchone()[0]==176
 assert d.execute("select count(*) from membership_register where family=?",(F,)).fetchone()[0]==0
 assert d.execute('select count(*) from r26_source_disposition').fetchone()[0]==2
 assert d.execute('select count(*) from r27_retained_nonmember_lexical_evidence').fetchone()[0]==6
 assert d.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()[0]==180
 assert d.execute('pragma integrity_check').fetchone()[0]=='ok' and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close();print('R27 corrected',sha(out))
if __name__=='__main__':run(*sys.argv[1:])
