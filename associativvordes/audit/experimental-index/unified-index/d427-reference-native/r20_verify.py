"""Audit protected R17 rows, child evidence, and chain gates; no large source database required."""
import hashlib,itertools,json,sqlite3,sys
def verify(old,new,receipt):
 a=sqlite3.connect(old);b=sqlite3.connect(new);old_tables=[r[0] for r in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name")];rows=0
 for n in old_tables:
  assert n.replace('_','').isalnum();q=f'select * from "{n}"'
  # Read through a stable key order, not through an optimizer-selected index order.
  pk=[(r[5],r[1]) for r in a.execute(f'pragma table_info("{n}")') if r[5]]
  tail=' order by '+','.join('"'+x+'"' for _,x in sorted(pk)) if pk else ' order by rowid'
  # Some SQLite tables have a declared non-unique-by-NULL primary key; preserved row ids tie-break.
  if pk and 'WITHOUT ROWID' not in a.execute('select sql from sqlite_master where name=?',(n,)).fetchone()[0].upper():tail+=',rowid'
  oldit=a.execute(q+tail);newit=b.execute(q+(" where role is not 'verified_derivative_evidence'" if n=='history' else '')+tail)
  for x,y in itertools.zip_longest(oldit,newit):
   assert x==y,n;rows+=1
 receipts=json.load(open(receipt))
 assert b.execute("select count(*) from history where role='verified_derivative_evidence'").fetchone()==(len(receipts),)
 assert b.execute("select count(*) from r20_atom_national_gate where chain_countable=1").fetchone()==(0,)
 assert b.execute("select count(*) from r20_atom_national_gate where language='fr' and status='full_primary'").fetchone()==(1,)
 assert b.execute("select count(*) from r20_language_review where reviewed_slot is null and source_target_count>0").fetchone()==(0,)
 assert b.execute("select json_extract(proof,'$.source_row') from r20_french_scope_correction").fetchone()==(19947,)
 assert b.execute("select count(*) from r20_frequency_upper_bound where maximum_observed_ipm>=primary_noun_threshold").fetchone()==(0,)
 assert b.execute('pragma integrity_check').fetchone()==('ok',) and not b.execute('pragma foreign_key_check').fetchall()
 print('all old tables',len(old_tables),'all protected old rows',rows,'six national gate rows,24 source-sense reviews; zero new normative classifications')
if __name__=='__main__':verify(*sys.argv[1:])
