import sqlite3,json,gzip,pathlib,shutil,hashlib,sys
from associative_candidate_selector import option,select,valid_derivative
from associative_selector_native import store_result
from admit_with_frequency import admit_complete,fill
from r97_present_profiles import build,T1,T2,FID,sent
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='47955a641a2574984aa39576ffcaf2228c79452766c57305c6624e932b26458d' and not pathlib.Path(dst).exists();shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));inv=json.load(open('r96_lexical_audit_words.json'));p=json.load(gzip.open('r96-audit-ranks.json.gz'))
c.executescript("""create table selected_family_sense(family text references family,target text,candidate text references candidate_selector_result,decision text,primary key(family,target)) without rowid;
create table selected_member_scope_usage(family text references family,target text,entry_id text references entry,source text,primary key(family,target,entry_id)) without rowid;
create table selected_existing_lexical_form(family text references family,form text,documented_meaning text,source text,inherit_target_class int check(inherit_target_class=0),primary key(family,form,documented_meaning)) without rowid;""")
c.execute('savepoint two_targets_one_family');q1,i1=build(c,T1);r,added,_=admit_complete(c,q1,i1,inv,p);assert added and r['status']=='ordinary' and r['nonfull_with_derivative']==4
c.execute('insert into selected_family_sense values(?,?,?,?)',(FID,T1,q1['id'],r['status']))
for l,row in q1['countries'].items():
 if r['countries'][l]['state']!='nonfull_with_derivative':continue
 for d in row.get('derivatives',[]):
  if valid_derivative(d,target=T1,lang=l):c.execute('insert into selected_member_scope_usage values(?,?,?,?)',(FID,T1,d['id'],d['national_lexeme_ref']))
q2,i2=build(c,T2);r2=select(q2);assert r2['status']=='ordinary' and r2['nonfull_with_derivative']==4;store_result(c,q2,r2)
c.execute('insert into selected_family_sense values(?,?,?,?)',(FID,T2,q2['id'],r2['status']))
for l,row in q2['countries'].items():
 if r2['countries'][l]['state']=='nonfull_with_derivative':
  for d in row.get('derivatives',[]):
   if valid_derivative(d,target=T2,lang=l):c.execute('insert into selected_member_scope_usage values(?,?,?,?)',(FID,T2,d['id'],d['national_lexeme_ref']))
 if r2['countries'][l]['operands'].get('v')!='pass':continue
 for o in row['operands'].get('v',{}).get('options',[]):
  if option('v',o,target=T2,lang=l)!='pass':continue
  pc=o.get('primary_member')
  if not pc:continue
  mid=pc['id']
  if not c.execute('select 1 from history where id=?',(mid,)).fetchone():
   c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'verb',?,?,'primary','verified_primary_scope')",(mid,FID,l,pc['lexeme'],pc['word'],T2,sent[T2]))
   c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,FID,l,pc['word'],T2,pc['source'],pc['verified_lower_ipm'],pc['source_ref']));c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(FID,l,pc['word']))
  c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,FID,l,T2,'v'))
  c.execute('insert into national_scope_primary_receipt values(?,?,?,?,?,?,?)',(mid,FID,l,T2,'v',pc['verified_lower_ipm'],pc['source_ref']))
c.execute('insert into selected_existing_lexical_form values(?,?,?,?,0)',(FID,'present','подарок','Методология, с.120, gratie por present. No automatic extension of either verb admission to gift.'))
coverage=fill(c,FID,inv,p);assert coverage['lemmas']==8
assert c.execute("select count(*) from entry e join model m on e.model=m.id where m.family=?",(FID,)).fetchone()==(4,)
assert c.execute('select count(*) from primary_operand_scope where family=?',(FID,)).fetchone()==(6,)
assert c.execute('select count(*) from selected_member_scope_usage where family=?',(FID,)).fetchone()==(8,)
c.execute('release two_targets_one_family')
v='current_candidate_source_disposition';before=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(before.replace(v,'r96_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.donor_form='praesentāre' and p.target_synset in ('00901103-v','00772967-v') then 'R97_independently_verified_scopes_in_one_native_present_family' else p.latest_disposition end latest_disposition from r96_current_source_status p")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(7,)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(176,)
assert not c.execute('select 1 from unified_index_native_frequency_work_status where expected_lists!=checked_lists').fetchone()
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('R19 7; families 176; sha',sha(dst))
