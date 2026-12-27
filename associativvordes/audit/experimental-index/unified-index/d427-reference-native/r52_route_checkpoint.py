"""python r52_route_checkpoint.py recovered-r51.sqlite d423-reference.sqlite recovered-r52.sqlite
Materializes only 287 already-decided route rows, not parallel family data. Historical views and all etalon objects remain available."""
import sqlite3,pathlib,shutil,hashlib,sys,json,time,statistics
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='aab386bf6968b49e24ca5a79b042047ff5737cda91ffe5a447f3f3d115fd0751'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
v='current_candidate_source_disposition';cols=['target_synset','donor_language','donor_form','source_ids','r20','disposition','current_disposition','stage1_disposition','latest_disposition'];sql='select '+','.join(cols)+' from '+v+' order by target_synset,donor_language,donor_form'
before=time.monotonic();rows=c.execute(sql).fetchall();old_elapsed=time.monotonic()-before
assert len(rows)==len({r[:3] for r in rows})==287
digest=hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
old=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(old.replace(v,'r51_legacy_source_route_view',1))
c.executescript("""create table r52_r19_route_checkpoint(target_synset text,donor_language text,donor_form text,source_ids text,r20 int,disposition text,current_disposition text,stage1_disposition text,latest_disposition text,primary key(target_synset,donor_language,donor_form)) without rowid;
create index r52_by_stage on r52_r19_route_checkpoint(latest_disposition,target_synset);
create table r52_route_equivalence(canonical_rows_sha256 text primary key,row_count int,identity_note text) without rowid;""")
c.executemany('insert into r52_r19_route_checkpoint values(?,?,?,?,?,?,?,?,?)',rows)
c.execute('drop view '+v);c.execute('create view '+v+' as select '+','.join(cols)+' from r52_r19_route_checkpoint')
after=[]
for i in range(5):
 tick=time.monotonic();assert c.execute(sql).fetchall()==rows;after.append(time.monotonic()-tick)
c.execute('insert into r52_route_equivalence values(?,?,?)',(digest,len(rows),'Exact nine-column row equivalence in sorted original source-key order; the dynamic historical SQL remains available in r51_legacy_source_route_view. No family, chain role, status, primary evidence or candidate decision is modified.'))
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(55,)
assert c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()==(52,)
for tab,n in [('current_boundary_eligible_family',140),('current_boundary_model',4078),('current_boundary_entry',8279)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('rows_sha',digest,'old_s',old_elapsed,'new_median_s',statistics.median(after),'SHA256',sha(dst),flush=True)
