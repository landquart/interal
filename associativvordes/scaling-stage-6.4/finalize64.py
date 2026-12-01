#!/usr/bin/env python3
import hashlib,json,sqlite3,time,resource
from pathlib import Path
R=Path(__file__).resolve().parent;O=R/'result'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def main():
 t=time.monotonic();p=O/'experimental-index.sqlite';d=ro(p);files=[]
 for name,rel,h,size in d.execute('select * from artifact order by name'):
  q=O/rel;assert q.stat().st_size==size and sha(q)==h,name
  files.append({'name':name,'path':rel,'sha256':h,'bytes':size})
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 assert d.execute('select count(*) from candidate').fetchone()==(923525,)
 assert d.execute('select count(*) from evidence_state').fetchone()==(923525,)
 assert d.execute('select count(*) from unit').fetchone()==(233933,)
 d.execute('attach database ? as f',((O/'freq100/frequency.sqlite').resolve().as_uri()+'?mode=ro',))
 # spelling-level positive IPM only, no claim of sense-specific frequency.
 d.execute('create temp table positive(language text,word text,mode text,primary key(language,word,mode)) without rowid')
 d.execute("insert into positive select distinct h.language,h.word,h.mode from f.hit h join f.raw r on h.source=r.source and h.rank=r.rank where h.match='exact' and r.ipm>0")
 d.execute('create temp table positive_candidate(candidate text primary key) without rowid')
 d.execute('insert into positive_candidate select distinct p.candidate from f.candidate_profile p join positive x using(language,word,mode)')
 bylang=[list(r) for r in d.execute('select c.language,count(*),count(p.candidate),sum(e.ru_links+e.de_links+e.glemm_links+e.vasmer_links>0) from candidate c join evidence_state e on e.candidate=c.id left join positive_candidate p on p.candidate=c.id group by c.language order by c.language')]
 stats={'schema':'stage64-final-audit/1','all_shard_pins_verified':len(files),'catalog_integrity_and_foreign_keys':True,'candidate_occurrences':923525,'source_units':233933,'source_units_normative_not_assessed':d.execute("select count(*) from unit where normative_status='not_assessed'").fetchone()[0],'candidate_statuses':dict(d.execute('select documentary_task_status,count(*) from evidence_state group by documentary_task_status')),'scoped_decisions':{k:{'count':n,'working':w} for k,n,w in d.execute('select eligibility,count(*),sum(working_membership) from decision group by eligibility')},'by_language_columns':['language','candidate_occurrences','positive_exact_spelling_ipm','any_source_support'],'by_language':bylang,'catalog_sha256':sha(p),'shards':files,'audit_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'independent_quality_metrics':None,'production_changed':False}
 d.close();(O/'final-audit.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
