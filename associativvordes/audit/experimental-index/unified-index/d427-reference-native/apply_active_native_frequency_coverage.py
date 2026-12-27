"""Populate the original native lexical_ipm table, not a second index. Distinguish checked-list absence from numerical zero and raw frequency from a target-sense guarantee."""
import sqlite3,sys,pathlib,shutil,hashlib,gzip,json,collections
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
raw,out,ref,receipt=sys.argv[1:];assert sha(raw)=='7ed20f33e3962da94e8f142e2fe0f1140345e8544af9f6832dcf18028f1c88bb' and not pathlib.Path(out).exists()
d=json.load(gzip.open(receipt));assert not d['prior_diff'] and not d['ambiguous'],(len(d['prior_diff']),len(d['ambiguous']))
shutil.copyfile(raw,out);c=sqlite3.connect(out);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create view unified_index_native_frequency_keys as select m.family family_id,m.language lang,e.word from current_boundary_entry e join current_boundary_model m on m.id=e.model union select h.family,h.language,h.word from history h join current_boundary_eligible_family f on f.id=h.family where h.role='primary' union select native_family,lang,word from reference140_member union select o.family_id,o.language,o.lemma from candidate_frequency_work_order o join current_boundary_eligible_family f on f.id=o.family_id;
create table r93_native_missing_list_receipt(lang text,word text,source text,source_rank int,prior_state text,primary key(lang,word,source)) without rowid;
create view unified_index_native_member_lexical_frequencies as select w.family_id,w.lang,w.word,p.source,p.ipm,p.observed_key,p.state from unified_index_native_frequency_keys w join lexical_ipm p on p.lang=w.lang and p.word=w.word;
create view unified_index_native_frequency_work_status as select o.family_id,o.language,o.lemma,count(p.source) checked_lists,count(p.ipm) observed_lists,(select count(*) from source30 s where s.language=o.language) expected_lists from candidate_frequency_work_order o join current_boundary_eligible_family f on f.id=o.family_id left join lexical_ipm p on p.lang=o.language and p.word=o.lemma group by 1,2,3;
""")
for l,w,s,v,actual,mode,r in d['new']:
 assert v is None or v>=0
 c.execute('insert or ignore into freq_keys values(?,?)',(l,w))
 c.execute('insert into lexical_ipm values(?,?,?,?,?,?)',(l,w,s,v,actual,mode))
 c.execute('insert into r93_native_missing_list_receipt values(?,?,?,?,?)',(l,w,s,r,'missing_native_list_row'))
q="select distinct lang,word from unified_index_native_frequency_keys";keys=c.execute('select count(*) from ('+q+')').fetchone()[0];n=c.execute('select count(*) from ('+q+') k join lexical_ipm l on l.lang=k.lang and l.word=k.word').fetchone()[0]
assert (keys,n)==(d['unique'],d['expected'])
assert not c.execute('select 1 from ('+q+') k where (select count(*) from lexical_ipm l where l.lang=k.lang and l.word=k.word)!=(select count(*) from source30 s where s.language=k.lang) limit 1').fetchone()
assert not c.execute('select 1 from unified_index_native_frequency_work_status where expected_lists!=checked_lists').fetchone()
assert dict(c.execute('select state,count(*) from ('+q+') k join lexical_ipm l on l.lang=k.lang and l.word=k.word group by state'))==d['checked']
assert c.execute("select count(*) from lexical_ipm where ipm is not null and state='not_observed'").fetchone()==(0,)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(174,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();print('keys',keys,'observations',n,'new',len(d['new']),'positive',sum(r[3] is not None for r in d['new']),'orders',c.execute('select count(*) from unified_index_native_frequency_work_status').fetchone());c.close();print('SHA256',sha(out))
