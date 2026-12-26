from r24prep import *
import shutil,itertools
P=pathlib.Path('/tmp/d424-r24-verified.sqlite');assert not P.exists();shutil.copyfile('/tmp/d424-final-r24.sqlite',P);s=sqlite3.connect(P)
H=json.load(open('/tmp/r24-heads-private.json'));mh=json.load(open('/tmp/r24-extra-hits.json'));choices={'fr':{34:0,237:0,213:0},'es':{62:0},'en':{871:0,486:2,267:0,1140:1}}
s.execute('create table definition_lexical_sense_evidence_r24(id text primary key references derivative_reading_r24(id),dictionary_line integer,parent_dictionary_sense text,child_dictionary_sense text,relation_scope text)')
for l,ii in choices.items():
 for i,childidx in ii.items():
  n,w,p,cp,pp,g,le,ps,ad=R[l,i];id,fam,pg,form=ps[0];key=f'GLeMM2:{l}:{n}';hits=[x for x in mh[l] if x[0]==i];assert len(hits)==1 and form.lower() in w.lower() and form.lower() in p.lower()
  _,_,_,ln,pid,_,_=hits[0];cid=H['|'.join([l,w,cp])][childidx][0];assert s.execute('select status from derivative_scope_ledger_r24 where source_row_id=?',(key,)).fetchone()==('needs_evidence',)
  s.execute("update derivative_scope_ledger_r24 set status='supported_scoped',reason='parent sense specifically lists derivative; parent/child readings, direction, retained segment, and D423 target explicitly compared' where source_row_id=?",(key,))
  s.execute('insert into derivative_reading_r24 values(?,?,?,?,?,?,?,?,?,?)',(key,fam,l,w,cp,p,pp,id,form,hashlib.sha256(g.encode()).hexdigest()));s.executemany('insert into derivative_lookup_r24 values(?,?,?,?)',[(key,*z[:3]) for z in ad])
  s.execute('insert into definition_lexical_sense_evidence_r24 values(?,?,?,?,?)',(key,ln,pid,cid,'derived on specified individual parent sense; not global derived field'))
s.commit();print(s.execute('select status,count(*) from derivative_scope_ledger_r24 group by status').fetchall());print(s.execute('select language,count(*) from derivative_reading_r24 group by language').fetchall());print(s.execute('select count(distinct family), count(distinct language||char(9)||child) from derivative_reading_r24').fetchone());print('locators',s.execute('select count(*),count(distinct shard||char(9)||child_ordinal) from derivative_lookup_r24').fetchone())
assert s.execute('pragma integrity_check').fetchone()==('ok',) and not s.execute('pragma foreign_key_check').fetchall()
for n, in r.execute("select name from sqlite_master where type='table'"):
 for x,y in itertools.zip_longest(r.execute(f'select * from "{n}"'),s.execute(f'select * from "{n}"')):assert x==y
print(s.execute("select reason,count(*) from derivative_scope_ledger_r24 where status='needs_evidence' group by reason").fetchall())
s.close();out=pathlib.Path('/tmp/d424-r24-verified.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(P,'d424-index.sqlite')
print(hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
