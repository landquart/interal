"""Lossless refresh of the current original-screen view. Full previous decision chain preserved; compare whole rows and all 287 source identities. Timing does not enter the SQLite bytes."""
import sys,sqlite3,pathlib,shutil,time,hashlib,json,collections
src,dst,ref=sys.argv[1:];sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(src)=='3a886f845c3f6fb95a127b1b69e4fc25acfc36e8d163441bffc2212dc2d9b214' and not pathlib.Path(dst).exists()
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));v='current_candidate_source_disposition'
cols=('target_synset','donor_language','donor_form','source_ids','r20','disposition','current_disposition','stage1_disposition','latest_disposition');assert tuple(x[1] for x in c.execute('pragma table_info('+v+')'))==cols
st=time.monotonic();rr=sorted(c.execute('select * from '+v).fetchall());rt=time.monotonic()-st;print('full_read',len(rr),round(rt,5),flush=True)
assert len(rr)==287 and len({r[:3] for r in rr})==287 and sum(r[-1]=='individual_source_sense_review_outstanding' for r in rr)==6
digest=hashlib.sha256(json.dumps(rr,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
c.execute('create table r99_verified_r19_source_snapshot(target_synset text,donor_language text,donor_form text,source_ids text,r20 int,disposition text,current_disposition text,stage1_disposition text,latest_disposition text,primary key(target_synset,donor_language,donor_form)) without rowid')
c.executemany('insert into r99_verified_r19_source_snapshot values(?,?,?,?,?,?,?,?,?)',rr);c.execute('create index r99_active_r19_by_result on r99_verified_r19_source_snapshot(latest_disposition,target_synset)');prev=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(prev.replace(v,'r98_historical_source_status_generator',1));c.execute('drop view '+v);c.execute('create view '+v+' as select * from r99_verified_r19_source_snapshot')
q="select target_synset,donor_language,donor_form,source_ids from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding' order by 1,2,3";s=time.monotonic()
for _ in range(100):cur=c.execute(q).fetchall()
rtnew=(time.monotonic()-s)/100
assert len(cur)==6 and sorted(c.execute('select * from '+v).fetchall())==rr
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(176,) and not c.execute('select 1 from unified_index_native_frequency_work_status where expected_lists!=checked_lists').fetchone()
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('rows_sha',digest,'new_filtered_read',round(rtnew,7),'sha',sha(dst))
