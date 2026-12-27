"""Install independently scoped national primary evidence; preserve the distinction between an existing family and a mere candidate target."""
import argparse,pathlib,json,math,sqlite3,gzip,shutil,hashlib,sys
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
F='method:p28:atom'
def lower(k,n):
 z=1.96;p=k/n
 return (p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
def main(src,out,rcpt):
 assert sha(src)=='c86170a066bf347eb4778db7fdf31f20218148be74df71576b5577df7aa19c85' and not pathlib.Path(out).exists()
 r=json.loads(pathlib.Path(rcpt).read_bytes());rows=r['positive_preselection_by_meaning_not_source_popularity'];assert set(rows)=={'atom','autumn','urine'}
 with open(src,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r23_primary_review(donor text,target_synset text,language text,word text,source text,pos text,sense_key text,lower_ipm real,method text,native_family text references family,proof text,primary key(donor,target_synset,language,word),foreign key(donor,target_synset) references r20_candidate_review(donor,target_synset)) without rowid')
 for w,v in sorted(rows.items()):
  k=v['confirmed'];n=v['inspected'];M=v['frame_size'];B=v['max_deletion_cost'];N=v['denominator']
  assert N==50335501 and len(set(v['confirmed_indices']))==k and all(0<=i<n for i in v['confirmed_indices'])
  num=k-B if w=='urine' else M*lower(k,n)-B
  ipm=num/N*1e6;assert abs(ipm-v['lower_ipm'])<1e-10 and ipm>=3 and ipm<=v['source_list_noun_ipm']
  if w=='urine':assert n==M and k==226 and B==74 and num==152
  d.execute('insert into r23_primary_review values(?,?,?,?,?,?,?,?,?,?,?)',(v['donor'],v['target'],'en',w,'EMC','noun',v['sense_key'],ipm,v['method'],F if w=='atom' else None,json.dumps(v,ensure_ascii=False,sort_keys=True)))
 mid='r23:primary:en:atom:14619225-n';v=rows['atom']
 assert d.execute("select count(*) from history where family=? and language='en' and role='primary'",(F,)).fetchone()==(0,)
 d.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,'en',?,'atom','noun',?,?,'primary','verified_primary_scope')",(mid,F,'PWN30:'+v['sense_key'],v['target'],'атом химического элемента'))
 d.execute("insert into primary_operand_scope values(?,?,'en',?,'n')",(mid,F,v['target']))
 d.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,F,'en','atom',v['target'],'EMC_R23_final_scope',v['lower_ipm'],v['sample_address_hash']))
 d.execute('create table r23_previous_family_gate as select * from r20_atom_national_gate where family=? and language=?',(F,'en'))
 d.execute("update r20_atom_national_gate set primary_scope=?,chain_countable=0,status='full_primary',reason='R23 corpus-confirmed EN noun atom in the required physical sense; p28 noun only, p29 do not count national associative chain' where family=? and language='en'",(mid,F))
 d.execute("update r20_entry_evidence set gate_disposition='no_associative_chain_full_primary' where family=? and language='en'",(F,))
 d.execute("update history set disposition='no_associative_chain_full_primary' where family=? and language='en' and role='verified_derivative_evidence'",(F,))
 d.execute('create table r23_source_scope_caution(word text primary key,source_scope text,proof text) without rowid')
 d.execute('insert into r23_source_scope_caution values(?,?,?)',('pile','stage1_upper_not_transferred_to_final_EMC',json.dumps(r['pile_stage1_only'],sort_keys=True)))
 assert d.execute('select count(*) from membership_register where kind="primary"').fetchone()==(172,)
 assert d.execute("select language from r20_atom_national_gate where status='full_primary' order by language").fetchall()==[('en',),('fr',)]
 assert d.execute("select count(*) from r20_atom_readings where language='en' and status='full_primary' and chain_countable=0 and kind='primary'").fetchone()==(1,)
 assert d.execute('select count(*) from entry').fetchone()==(8279,) and d.execute('select count(*) from family').fetchone()==(137,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close();print('R23',sha(out))
if __name__=='__main__':main(*sys.argv[1:])
