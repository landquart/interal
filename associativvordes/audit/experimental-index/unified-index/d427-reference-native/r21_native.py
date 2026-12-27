"""Append the R21 six-language review to the R20 working file without changing lexical families or approved entries."""
import sys,sqlite3,gzip,json,hashlib,shutil,pathlib
def sha(f):
 with open(f,'rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def main(src,out,rcpt):
 assert sha(src)=='1b29e9ae82955f48437d7973c15dbd4f6268e98be89003c6d2a920eb62dae304'
 assert not pathlib.Path(out).exists()
 r=json.loads(gzip.decompress(pathlib.Path(rcpt).read_bytes()));assert len(r['pairs'])==287 and len(r['target_reviews'])==138
 with open(src,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r21_target_route(target_synset text primary key,lexical_screen int not null,adjudication text) without rowid')
 d.execute('create table r21_source_sense(target_synset text references r21_target_route,donor_language text,donor_form text,source_ids text,r20 int not null,disposition text,primary key(target_synset,donor_language,donor_form)) without rowid')
 d.execute('create table r21_reference_control(family text references family,target_synset text,report text not null,primary key(family,target_synset)) without rowid')
 for s,v in sorted(r['target_reviews'].items()):d.execute('insert into r21_target_route values(?,?,?)',(s,v['maximum_lexical_screen_languages'],json.dumps(v['adjudication'],ensure_ascii=False,sort_keys=True) if 'adjudication' in v else None))
 for p in r['pairs']:d.execute('insert into r21_source_sense values(?,?,?,?,?,?)',(p['target'],p['source_language'],p['source_form'],json.dumps(p['original_source_ids']),int(p['previous_R20']),p['current_disposition']))
 q=r['positive_control'];d.execute('insert into r21_reference_control values(?,?,?)',(q['positive_control_family'],q['target'],json.dumps(q,sort_keys=True)))
 assert d.execute('select count(*) from family').fetchone()==(137,) and d.execute('select count(*) from entry').fetchone()==(8279,)
 assert d.execute("select count(*) from r21_target_route where adjudication is not null").fetchone()==(10,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close();print('R21 SQLite',sha(out))
if __name__=='__main__':main(*sys.argv[1:])
