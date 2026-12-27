"""Append individual target decisions to the established R23 database; retain all source observations and old family membership."""
import sqlite3,json,gzip,pathlib,shutil,hashlib,sys
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(source,out,r):
 assert sha(source)=='3cfeb672c66931f55d84fa3cbde5e07986fd2199157bf0759a7e73125da83614' and not pathlib.Path(out).exists()
 q=json.loads(gzip.decompress(pathlib.Path(r).read_bytes()))
 with open(source,'rb') as a,open(out,'xb') as f:shutil.copyfileobj(a,f)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r24_sense_type(target_synset text primary key references r21_target_route,reference_form text,checked_languages int,disposition text,review text not null) without rowid')
 for s,v in sorted(q['r24'].items()):d.execute('insert into r24_sense_type values(?,?,?,?,?)',(s,v['reference'],v['verified_language_count'],v['disposition'],json.dumps(v,ensure_ascii=False,sort_keys=True)))
 d.execute("""create view r24_current_source_status as select p.*,case when e.source_id is not null then 'rejected_specific_wrong_donor_sense' when r.disposition like 'type3_procedure_passed%' or r.disposition like 'existing_methodology_word%' then 'additional_target_route_resolved_in_R24' else p.disposition end current_disposition from r21_source_sense p left join r22_checked_source_error e on (e.target_synset,e.donor_language,e.donor_form)=(p.target_synset,p.donor_language,p.donor_form) left join r24_sense_type r using(target_synset)""")
 assert d.execute("select count(*) from r24_current_source_status where current_disposition='individual_source_sense_review_outstanding'").fetchone()==(q['stage_summary']['previously_unseen_R19_pairs_left'],)
 assert d.execute('select count(*) from r24_current_source_status').fetchone()==(287,)
 assert d.execute('select count(*) from family').fetchone()==(137,) and d.execute('select count(*) from entry').fetchone()==(8279,) and d.execute("select count(*) from membership_register where kind='primary'").fetchone()==(172,)
 assert not d.execute('pragma foreign_key_check').fetchall() and d.execute('pragma integrity_check').fetchone()==('ok',)
 d.commit();d.close();print('R24',sha(out))
if __name__=='__main__':run(*sys.argv[1:])
