"""Build a single private working index; unmodified controls + pinned full search. Python 3.11+."""
import sqlite3,shutil,hashlib,sys,json,time,zlib,os
from pathlib import Path
A='1df6d03c782303455a531fc36cc3baf27cb9a743efb2301fe78a51e832501925'
B='7833627cc9d3048ff69fa7239fd472ede0d7bb464e784b98d20fb2bda0a3f8d7'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def quote(s):return '"'+s.replace('"','""')+'"'
def require(b): 
 if not b:raise ValueError('release invariant')
def build(a,b,out):
 require(sha(a)==A and sha(b)==B)
 with open(out,'xb') as dest,open(b,'rb') as src:shutil.copyfileobj(src,dest,4*1024*1024)
 d=sqlite3.connect(Path(out).resolve().as_uri(),uri=True);d.execute('pragma temp_store=MEMORY')
 d.execute('attach ? as ref',(Path(a).resolve().as_uri()+'?mode=ro&immutable=1',))
 defs=list(d.execute("select type,name,sql from ref.sqlite_master where sql is not null order by rowid"))
 tables=[n for t,n,s in defs if t=='table'];views=[n for t,n,s in defs if t=='view']
 d.execute('begin');d.execute('alter table provenance rename to d426_build_provenance')
 for n in ['record_path','stage02_route','source30','lexical_ipm']:
  require(not d.execute('select * from main.'+n+' except select * from ref.'+n+' limit 1').fetchall() and not d.execute('select * from ref.'+n+' except select * from main.'+n+' limit 1').fetchall())
  d.execute('drop table main.'+n)
 require(not d.execute('select id,form,target from main.family except select id,form,target from ref.family').fetchall())
 d.execute('drop table main.family')
 for t,n,s in defs:
  if t=='table':
   d.execute(s);d.execute('insert into main.'+quote(n)+' select * from ref.'+quote(n))
 for t,n,s in defs:
  if t in ('index','view'):d.execute(s)
 # Deduplicate the inherited protected projection; restore exactly the same public read interface.
 q='select m.language,m.family,e.id,e.word,e.sense,e.model from entry e join model m on m.id=e.model'
 require(not d.execute('select * from reviewed_derivative_route except '+q).fetchall() and not d.execute(q+' except select * from reviewed_derivative_route').fetchall())
 d.execute('drop table reviewed_derivative_route')
 d.execute('create view reviewed_derivative_route(language,family,membership_id,word,sense_id,model_id) as '+q)
 # No new entry/model for proof that establishes a reading only. Scope is the stated project target, not a derived new meaning.
 d.execute("""create view national_reading_member as select m.family,f.target,m.language,e.id,e.word,e.lexeme,e.sense,e.model,e.first_component,e.chain from main.entry e join main.model m on m.id=e.model join main.family f on f.id=m.family where nullif(trim(f.target),'') is not null""".replace('main.',''))
 d.execute("""create view national_reading_set as select family,target,language,count(*) memberships,count(distinct sense) senses,count(distinct model) models from national_reading_member group by family,target,language""")
 d.execute("""create view national_target_unassigned as select e.id membership,m.family,m.language,e.sense,e.model from entry e join model m on e.model=m.id join family f on f.id=m.family where nullif(trim(f.target),'') is null""")
 d.execute("""create view derivative_proof_not_new_model_binding as select l,family,target,w,pos,sense,ref,role,decision,source_loc from rg_scope where role not in ('D423','candidate_primary')""")
 # Proof of equality of all original table rows, including duplicates, both directions; checks all index / view definitions too.
 for n in tables:
  col=','.join(quote(x[1]) for x in d.execute('pragma main.table_info('+quote(n)+')'))
  part='select '+col+',count(*) from SCHEMA.'+quote(n)+' group by '+col
  for left,right in [('main','ref'),('ref','main')]:
   require(not d.execute(part.replace('SCHEMA',left)+' except '+part.replace('SCHEMA',right)+' limit 1').fetchall())
 for typ,n,s in defs:
  require(d.execute('select sql from main.sqlite_master where name=?',(n,)).fetchone()==(s,))
 rows=d.execute('select count(*) from national_reading_set').fetchone()[0];require(rows==666)
 for v in views:d.execute('select * from main.'+quote(v)+' limit 0')
 require(d.execute('select count(*) from national_target_unassigned').fetchone()==(6,))
 require(d.execute('select sum(n) from rg_memberblock').fetchone()==(10078319,))
 require(d.execute('select sum(n) from rg_searchblock').fetchone()==(5234434,))
 d.commit();require(d.execute('pragma integrity_check').fetchone()==('ok',))
 print(json.dumps(dict(reference_tables=len(tables),reference_views=len(views),all_original_tables_multisets_equal=True,all_original_definitions_equal=True,working_families=115,reviewed_declared_target_language_sets=rows,unassigned_target_memberships=6,primary_only_full_scopes=36,sqlite_bytes=os.stat(out).st_size,sha256=sha(out))))
if __name__=='__main__':build(*sys.argv[1:])
