#!/usr/bin/env python3
"""Full finite source catalog with exact source-reading IDs and revised scoped eligibility.
No automatic promotion from spelling, reachability, frequency or source formation slots.
"""
import collections,hashlib,itertools,json,math,os,resource,shutil,sqlite3,sys,time,unicodedata
from pathlib import Path
R=Path(__file__).parent.resolve(); O=R/'result'; PRIOR=Path('/mnt/data/stage63_work'); CLOSURE=Path('/mnt/data/stage63_closure/owner-closure.json'); sys.path.insert(0,str(R/'code/scaling-stage-6.2'))
from reading_evidence import classify,rd_id,EDITION
POLICY='owner-2026-12-02-index'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def gate(verified_identity,etymological,nondeformed,proven_negative=False,conflict=False):
 if conflict:return 'conflict'
 if not verified_identity:return 'unresolved'
 if proven_negative:return 'excluded'
 if etymological is True and nondeformed is True:return 'eligible'
 return 'unresolved'
def model_representative(rows,closed):
 # rows are confirmed lexical members, each distinct model/sense scope; interval comparisons only.
 if not closed or not rows:return None
 for i,lo,hi in rows:
  if lo is not None and all(j==i or (h is not None and lo>h) for j,l,h in rows):return i
 return None
def run_tests():
 # Controls are isolated fixtures, not linguistic evaluation labels.
 for e,d in itertools.product((True,False,None),repeat=2):
  assert gate(True,e,d)==('eligible' if e is True and d is True else 'unresolved')
 assert gate(False,True,True)=='unresolved' and gate(True,False,True,True)=='excluded'
 assert gate(True,True,True,False,True)=='conflict'
 assert model_representative([('a',30,40),('b',10,20)],True)=='a'
 assert model_representative([('a',30,40),('b',10,30)],True) is None
 assert model_representative([('a',30,40),('b',10,None)],True) is None
 assert model_representative([('a',30,40)],False) is None
 return 16

def main():
 t=time.monotonic();tests=run_tests();paths={'native':O/'native100/native.sqlite','frame':O/'frame.sqlite','typed':O/'typed100/typed.sqlite','candidates':O/'support100/candidates.sqlite','ru':O/'support100/wiki-ru.sqlite','de':O/'support100/wiki-de.sqlite','glemm':O/'support100/glemm.sqlite','vasmer':O/'support100/vasmer.sqlite','frequency':O/'freq100/frequency.sqlite','relation':O/'relation/relation-context.sqlite','formation':O/'formation/formation-frontier.sqlite','prior':O/'prior-decisions.sqlite'}
 if not paths['prior'].exists():shutil.copyfile(PRIOR/'prior-decisions.sqlite',paths['prior'])
 out=O/'experimental-index.sqlite';tmp=out.with_suffix('.partial');assert not out.exists() and not tmp.exists();d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma temp_store=FILE')
 for name,p in paths.items():
  if name not in ('relation','formation'):d.execute('attach database ? as '+name,(p.resolve().as_uri()+'?mode=ro',))
 d.executescript('''create table unit(id text primary key,language text,form text,gloss text,source_role text,canonical_element_id text,normative_status text);
 create table candidate(id text primary key,unit text references unit(id),source_id text,language text,word text,gloss text,channel text);
 create table source_article(edition text,line integer,language text,word text,pos text,raw_sha256 text,primary key(edition,line)) without rowid;
 create table source_reading(edition text,line integer,slot integer,id text unique,reading_status text,glosses text,primary key(edition,line,slot),foreign key(edition,line) references source_article(edition,line)) without rowid;
 create table article_link(candidate text references candidate(id),edition text,line integer,channel text,source_slot integer,primary key(candidate,edition,line,channel,source_slot),foreign key(edition,line) references source_article(edition,line)) without rowid;
 create table evidence_state(candidate text primary key references candidate(id),ru_links integer,de_links integer,glemm_links integer,vasmer_links integer,frequency_profiles integer,documentary_task_status text,canonical_sense_id text,canonical_model_id text);
 create table alignment(unit text references unit(id),element_id text,target text,payload text,primary key(unit,element_id)) without rowid;
 create table decision(id text primary key,family text,language text,lemma text,sense text,authority text,eligibility text,canonical_id text,working_membership integer,payload text);
 create table decision_candidate(decision text references decision(id),candidate text references candidate(id),primary key(decision,candidate)) without rowid;
 create table decision_reading(decision text references decision(id),edition text,line integer,slot integer,primary key(decision,edition,line,slot),foreign key(edition,line,slot) references source_reading(edition,line,slot)) without rowid;
 create table artifact(name text primary key,relative_path text,sha256 text,bytes integer);
 create table status(key text primary key,value text);
 create view candidate_reading as select distinct a.candidate,r.id as reading_id,r.edition,r.line,r.slot,r.reading_status from article_link a join source_reading r using(edition,line);
 create view unresolved_candidate as select c.*,e.documentary_task_status from candidate c join evidence_state e on e.candidate=c.id where e.documentary_task_status='unassessed';''')
 def count(t):return d.execute('select count(*) from '+t).fetchone()[0]
 with d:
  d.execute("insert into unit select 'E:'||a.id,a.language,a.form,a.gloss,'historical_anchor',NULL,'not_assessed' from frame.historical_anchor a join native.completed c on a.id=c.anchor")
  d.execute("insert into unit select 'W:'||e.edition||':'||e.line,e.language,e.word,NULL,e.role,NULL,'not_assessed' from frame.element e join typed.seed s using(edition,line)")
  d.execute('insert into candidate select * from candidates.candidate');assert count('unit')==233933 and count('candidate')==923525
  d.execute('create index candidate_unit on candidate(unit)');d.execute('create index candidate_spelling on candidate(language,word)')
  for ed in ('ru','de'):
   for line,lang,word,pos,h,raw in d.execute(f'select line,language,word,pos,raw_sha256,payload from {ed}.article order by line'):
    assert hashlib.sha256(raw).hexdigest()==h; x=json.loads(raw);assert (x['lang_code'],unicodedata.normalize('NFC',x['word']),x.get('pos'))==(lang,word,pos)
    d.execute('insert into source_article values (?,?,?,?,?,?)',(ed,line,lang,word,pos,h));d.executemany('insert into source_reading values (?,?,?,?,?,?)',((ed,line,i,rd_id(ed,line,i),classify(x,s),canon(s.get('glosses',[]))) for i,s in enumerate(x.get('senses',[]))))
   d.execute(f'insert into article_link select candidate,?,line,channel,-1 from {ed}.link',(ed,))
  for ed,line,l,w,p,h,raw in d.execute('select * from typed.article order by edition,line'):
   assert hashlib.sha256(raw).hexdigest()==h;old=d.execute('select language,word,pos,raw_sha256 from source_article where edition=? and line=?',(ed,line)).fetchone()
   if old:assert old==(l,w,p,h)
   else:
    x=json.loads(raw);d.execute('insert into source_article values (?,?,?,?,?,?)',(ed,line,l,w,p,h));d.executemany('insert into source_reading values (?,?,?,?,?,?)',((ed,line,i,rd_id(ed,line,i),classify(x,s),canon(s.get('glosses',[]))) for i,s in enumerate(x.get('senses',[]))))
  d.execute("insert into article_link select 'W:'||seed_edition||':'||seed_line||':'||edition||':'||line,edition,line,channel,source_slot from typed.link")
  d.execute('create index source_article_reverse on article_link(edition,line,candidate)')
  d.execute('''insert into evidence_state with r as (select candidate,count(*) n from ru.link group by candidate),e as (select candidate,count(*) n from de.link group by candidate),g as (select candidate,count(*) n from glemm.link group by candidate),v as (select candidate,count(*) n from vasmer.link group by candidate),f as (select candidate,count(*) n from frequency.candidate_profile group by candidate)
  select c.id,coalesce(r.n,0),coalesce(e.n,0),coalesce(g.n,0),coalesce(v.n,0),coalesce(f.n,0),'unassessed',NULL,NULL from candidate c left join r on c.id=r.candidate left join e on c.id=e.candidate left join g on c.id=g.candidate left join v on c.id=v.candidate left join f on c.id=f.candidate''')
  assert count('candidate')==count('evidence_state') and not d.execute('select 1 from evidence_state where frequency_profiles=0 limit 1').fetchone()
  doc=json.loads((R/'code/scaling-stage-6.2/documentary-reading-review.json').read_text())
  for a in doc['alignments']:
   assert d.execute('select language,form,gloss from unit where id=?',(a['unit'],)).fetchone()==tuple(a['native']);d.execute('insert into alignment values (?,?,?,?)',(a['unit'],a['element_id'],a['plan'][1],canon(a)))
  def add_dec(i,f,l,w,s,auth,elig,canonical,working,payload,ids=(),locs=()):
   d.execute('insert into decision values (?,?,?,?,?,?,?,?,?,?)',(i,f,l,w,s,auth,elig,canonical,int(working),canon(payload)))
   for c in sorted(set(ids)):
    # Candidate occurrence is a discovery path, not necessarily identity for all readings.
    assert d.execute('select language from candidate where id=?',(c,)).fetchone()==(l,)
    d.execute('insert into decision_candidate values (?,?)',(i,c))
   for a in locs:
    row=d.execute('select language,raw_sha256 from source_article where edition=? and line=?',(a['edition'],a['line'])).fetchone()
    assert row==(l,a['raw_sha256']),(i,row,a)
    assert d.execute('select 1 from source_reading where edition=? and line=? and slot=?',(a['edition'],a['line'],a['slot'])).fetchone()
    d.execute('insert into decision_reading values (?,?,?,?)',(i,a['edition'],a['line'],a['slot']))
  archive=[]
  for i,b,p in d.execute('select id,bucket,payload from prior.scoped_decision order by id'):
   x=json.loads(p);g=x.get('gates',{});sc=x['scope'];et=all(g.get(k) is True for k in ('correspondence','historicalMorphology','admissibleForm'));ident=all(g.get(k) is True for k in ('existence','sense'));neg=b=='excluded' and 'documented_correspondence_exclusion' in x.get('reasons',[]);elig=gate(ident,et,g.get('nonDeformed'),neg,g.get('consistent') is False)
   working=bool(elig=='eligible' and x.get('workingMembership') and x.get('lexicalHead') and x.get('frequency',{}).get('status')=='confirmed')
   add_dec('prior:'+i,sc.get('familyId') or sc.get('elementId'),sc['language'],sc['lemma'],x.get('identity',{}).get('gloss'), 'archived_documentary',elig,i,working,{'old_bucket':b,'original':x,'policy':POLICY})
   archive.append((b,elig,working))
  assert len(archive)==151
  closure=json.loads(CLOSURE.read_text());assert closure['policy']['version']==POLICY
  for x in closure['owner_decisions']:
   elig=gate(True,x['etymological_connection'],x['non_deformed'],x['decision']=='exclude');assert elig==('eligible' if x['decision']=='include' else 'excluded')
   add_dec('owner63:'+x['task_id']+':'+x['language'],x['family'],x['language'],x['lemma'],x['sense'],'owner_explicit',elig,None,False,x,x['candidate_discovery_ids'],x['exact_reading_locators'])
  for x in closure['stage62_reassessments']:
   elig=gate(True,x.get('etymological_connection'),x.get('non_deformed'));assert elig==('eligible' if x['decision']=='include' else 'unresolved')
   add_dec('recheck62:'+x['task_id'],x['family'],x['language'],x['lemma'],x.get('sense'),'documentary_reassessment',elig,None,False,x,[x['candidate_id']],x.get('exact_reading_locators',[]))
  prev=json.loads((PRIOR/'owner-overlay.json').read_text())
  for j,x in enumerate(prev['decisions']):
   loc=[];rid=x['reading_id']
   if rid:
    e,ln,slot=rid.split(':')[1],int(rid.split(':')[3]),int(rid.split(':')[4][1:]);h=d.execute('select raw_sha256 from source_article where edition=? and line=?',(e,ln)).fetchone()[0];loc=[{'edition':e,'line':ln,'slot':slot,'raw_sha256':h}]
   add_dec('overlay62:'+str(j),x['element_id'],x['language'],x['lemma'],rid,x['authority'],'excluded' if x['decision']=='excluded_from_this_family' else 'unresolved',None,False,x,[x['candidate']],loc)
  for j,x in enumerate(doc['reviews']):
   loc=[{'edition':x['edition'],'line':x['line'],'slot':x['slot'],'raw_sha256':x['raw_sha256']}]
   # These are historical documentary decisions; keep evidence and original status, do not
   # automatically turn semantic negatives into exclusions under the revised criteria.
   status='eligible' if x['decision']=='admissible_documentary_reading' else 'unresolved'
   add_dec('documentary62:'+str(j),x['element_id'],x['language'],x['lemma'],canon(x['glosses']),'previous_documentary_review',status,None,False,x,[x['candidate']],loc)
  d.execute("update evidence_state set documentary_task_status='scoped_decision_available' where candidate in (select candidate from decision_candidate)")
  # Preserve source paths and original evidence; no new canonical IDs manufactured.
  for name,p in paths.items():d.execute('insert into artifact values (?,?,?,?)',(name,os.path.relpath(p,O),sha(p),p.stat().st_size))
  d.execute('insert into status values (?,?)',('source_frame',canon({'denominator':233933,'processed':233933,'all_locked_stage63_sources':True,'new_canonical_memberships':0,'new_canonical_models':0,'policy':POLICY,'normative_universe_established':False,'unassessed_is_not_negative':True})))
 for k in ('ru','de','vasmer','glemm'):assert not d.execute(f'select candidate from {k}.link except select id from main.candidate limit 1').fetchone(),'orphan source link '+k
 assert not d.execute('select candidate from frequency.candidate_profile except select id from main.candidate limit 1').fetchone()
 assert d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall()
 bylang=[list(r) for r in d.execute('''select c.language,count(*),count(distinct c.word),sum(e.ru_links>0),sum(e.de_links>0),sum(e.glemm_links>0),sum(e.vasmer_links>0),sum(e.ru_links+e.de_links+e.glemm_links+e.vasmer_links>0) from candidate c join evidence_state e on c.id=e.candidate group by c.language order by c.language''')]
 # Read actual model registry, preserve all recorded alternatives; no choice unless the pool is proven closed.
 models=[json.loads(p) for p, in d.execute('select payload from prior.model')];assert len(models)==42
 model_states=collections.Counter('closed' if m.get('modelPoolClosed') else 'open' for m in models)
 stats={'schema':'stage64-source-catalog/1','counts':{k:count(k) for k in ('unit','candidate','source_article','source_reading','article_link','evidence_state','alignment','decision','decision_candidate','decision_reading')},'roles':dict(d.execute('select source_role,count(*) from unit group by source_role')),'reading_status':dict(d.execute('select reading_status,count(*) from source_reading group by reading_status')),'candidate_task_status':dict(d.execute('select documentary_task_status,count(*) from evidence_state group by documentary_task_status')),'decision_statuses':[list(r) for r in d.execute('select authority,eligibility,count(*),sum(working_membership) from decision group by authority,eligibility order by authority,eligibility')],'prior_151_replay':dict(collections.Counter(b+'|'+s+'|'+str(w) for b,s,w in archive)),'prior_models':len(models),'model_pool_states':dict(model_states),'coverage_columns':['language','candidates','distinct_spelling','ru','de','glemm','vasmer','any_support'],'by_language':bylang,'source_article_identity_not_canonical_lexeme':True,'new_canonical_memberships':0,'new_canonical_models':0,'policy_controls':tests,'scientific_acceptance':False,'production_changed':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 d.close();os.replace(tmp,out);stats['database_sha256']=sha(out);stats['database_bytes']=out.stat().st_size;stats['shards_bytes']=sum(p.stat().st_size for p in paths.values());(O/'catalog-receipt.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
