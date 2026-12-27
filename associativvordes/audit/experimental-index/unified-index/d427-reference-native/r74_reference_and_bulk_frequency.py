"""python r74_reference_and_bulk_frequency.py R73.sqlite D423.sqlite r74-full-reference-freq-evidence.json r73-cache-audit.json r74-cache-parts.json R74.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,gzip,collections
src,ref,proof,overview,parts,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='cccba726c66b2f1d5e16451028c6f22c5a96326d6e0bff15e826c3f59326a26f'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.load(open(proof));assert not p['prior_diff'] and not p['ambiguous'] and p['expected']==43556 and p['unique']==8596
assert len(set((x[0],x[1]) for x in p['new']))==45 and len(p['new'])==227
c.executescript("""create table r74_reference_missing_30_receipts(lang text,word text,source text,source_rank int,prior_state text,primary key(lang,word,source)) without rowid;
create table national_primary_frequency_cache(key_id text primary key,lang text,source_lexical_pos text,positive_file_mask int,upper_observed_ipm real) without rowid;
create table national_primary_frequency_source(ix int primary key,lang text,path text,blob text,rank_rows int) without rowid;""")
for l,w,sid,v,found,st,rank in p['new']:
 assert not c.execute('select 1 from lexical_ipm where lang=? and word=? and source=?',(l,w,sid)).fetchone()
 c.execute('insert or ignore into freq_keys values(?,?)',(l,w));c.execute('insert into lexical_ipm values(?,?,?,?,?,?)',(l,w,sid,v,found,st));c.execute('insert into r74_reference_missing_30_receipts values(?,?,?,?,?)',(l,w,sid,rank,'prior_missing_index_key'))
assert not c.execute("select 1 from (select distinct lang,word from reference140_member) r where (select count(*) from lexical_ipm l where l.lang=r.lang and l.word=r.word)!=(select count(*) from source30 s where s.language=r.lang) limit 1").fetchone()
proofdict=dict(c.execute("select state,count(*) from lexical_ipm l where exists(select 1 from (select distinct lang,word from reference140_member) r where r.lang=l.lang and r.word=l.word) group by state"));assert proofdict==p['checked']
a=json.load(open(overview));c.executemany('insert into national_primary_frequency_source values(?,?,?,?,?)',a['meta']);assert len(a['meta'])==30
for fn,h in json.load(open(parts)):
 f=pathlib.Path(parts).parent/fn;assert sha(f)==h;rows=json.loads(gzip.decompress(f.read_bytes()));c.executemany('insert into national_primary_frequency_cache values(?,?,?,?,?)',rows)
assert c.execute('select count(*) from national_primary_frequency_cache').fetchone()==(20127,)
assert c.execute('select count(*) from national_primary_frequency_cache where positive_file_mask=0 and upper_observed_ipm is not null').fetchone()==(0,)
c.executescript("""create view national_primary_word_precheck as select *,case when upper_observed_ipm is null then 'no_observation_not_zero' when upper_observed_ipm<3 then 'observed_below_noun_threshold' else 'verify_noun_POS_and_meaning' end noun_stage,case when upper_observed_ipm is null then 'no_observation_not_zero' when upper_observed_ipm<0.5 then 'observed_below_verb_threshold' else 'verify_verb_POS_and_meaning' end verb_stage from national_primary_frequency_cache;
create view reference140_frequency_coverage_by_family as select r.root,count(distinct x.source_id) members,count(l.source) source_cells,sum(l.ipm is not null) observed,sum(l.ipm is null) absent_not_zero from reference140_family r join reference140_member x on x.source_family=r.source_id join lexical_ipm l on l.lang=x.lang and l.word=x.word group by r.root;""")
assert c.execute('select count(*) from reference140_frequency_coverage_by_family').fetchone()==(140,)
assert dict(c.execute('select family_scope,count(*) from unified_index_family_catalog group by 1'))=={'owner_reference_140':140,'later_D423_owner':3,'additional_research':26}
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
observed=len([r for r in p['new'] if r[3] is not None]);unseen=c.execute('select count(*) from national_primary_frequency_cache where upper_observed_ipm is null').fetchone()[0];print('restored positive',observed,'not observed',len(p['new'])-observed,'bulk unobserved',unseen,'joined family source cells',c.execute('select sum(source_cells) from reference140_frequency_coverage_by_family').fetchone()[0]);c.commit();c.close();print('SHA256',sha(dst))
