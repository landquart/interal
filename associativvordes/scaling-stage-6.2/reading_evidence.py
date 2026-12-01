#!/usr/bin/env python3
"""Compile complete source-reading evidence for the frozen finite 5% proposal index.
Separate source-reading identity, target alignment, scoped documentary adjudication,
canonical membership, and model acceptance. No source or spelling match is a promotion.
"""
import collections, hashlib, json, os, sqlite3, sys, time, unicodedata
from pathlib import Path
PINS={'index':'ac8d5471abca6c639a27e03ea9fe4724ae713c90cb13782a2dff28a8e2b10964','proof':'ab5c1095413a3f87730a583cad86df425ceef188f2f37e2f08a71e47ae64a791'}
EDITION={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def rd_id(e,n,s):return f'wiki:{e}:{EDITION[e]}:{n}:s{s}'
def classify(article,sense):
 tags=set(article.get('tags',[]))|set(sense.get('tags',[]));form=bool(article.get('form_of') or sense.get('form_of') or 'form-of' in tags);alt=bool(article.get('alt_of') or sense.get('alt_of') or 'alt-of' in tags)
 if form:return 'inflection_recorded'
 if alt:return 'alternative_recorded'
 if 'no-gloss' in tags or not any(isinstance(g,str) and g.strip() for g in sense.get('glosses',[])):return 'gloss_missing'
 return 'unmarked_reading'
def run(index,proof,review,out):
 start=time.monotonic();check(sha(index)==PINS['index'] and sha(proof)==PINS['proof'],'input lock');spec=json.loads(review.read_text());out.mkdir(exist_ok=True,parents=True);target=out/'reading-evidence.sqlite';part=out/'reading-evidence.partial.sqlite';check(not target.exists() and not part.exists(),'fresh output required')
 d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('attach database ? as src',(f'file:{index}?mode=ro',));d.execute('attach database ? as prior',(f'file:{proof}?mode=ro',))
 d.executescript('''create table article(edition text,line integer,language text,word text,pos text,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;
 create table reading(id text primary key,edition text,line integer,slot integer,reading_status text,glosses text,payload text,unique(edition,line,slot),foreign key(edition,line) references article(edition,line));
 create table candidate(id text primary key,unit text,source_id text,language text,word text,channel text);
 create table article_link(candidate text references candidate(id),edition text,line integer,channel text,source_slot integer,primary key(candidate,edition,line,channel,source_slot),foreign key(edition,line) references article(edition,line)) without rowid;
 create table candidate_reading(candidate text references candidate(id),reading_id text references reading(id),primary key(candidate,reading_id)) without rowid;
 create table alignment(unit text,element_id text,target text,kind text,source_gloss text,review_payload text,primary key(unit,element_id)) without rowid;
 create table documentary_decision(unit text,element_id text,candidate text references candidate(id),reading_id text references reading(id),status text,payload text,primary key(unit,element_id,candidate,reading_id),foreign key(unit,element_id) references alignment(unit,element_id),foreign key(candidate,reading_id) references candidate_reading(candidate,reading_id)) without rowid;
 create table meta(k text primary key,v text);
 create view aligned_candidate_review as select a.unit,a.element_id,c.id as candidate,c.language,c.word,(select count(*) from candidate_reading r where r.candidate=c.id) as native_readings,(select count(*) from documentary_decision d where d.unit=a.unit and d.element_id=a.element_id and d.candidate=c.id) as reviewed_readings from alignment a join candidate c on c.unit=a.unit;''')
 with d:
  d.execute('insert into candidate select id,unit,source_id,language,word,channel from src.scope_candidate order by id')
  # Include every original article. Exact overlapping locators across channels must have identical bytes.
  for ed in ('ru','de'):
   for line,lang,word,pos,h,raw in d.execute(f'select line,language,word,pos,raw_sha256,payload from src.{ed}_article order by line'):
    check(hashlib.sha256(raw).hexdigest()==h,'article bytes');x=json.loads(raw);check((x['lang_code'],unicodedata.normalize('NFC',x['word']),x.get('pos'))==(lang,word,pos),'article identity');d.execute('insert into article values (?,?,?,?,?,?,?)',(ed,line,lang,word,pos,h,raw))
   d.execute(f"insert into article_link select candidate,?,line,channel,-1 from src.{ed}_link order by candidate,line,channel",(ed,))
  for ed,line,l,w,p,h,raw in d.execute('select * from src.typed_article order by edition,line'):
   check(hashlib.sha256(raw).hexdigest()==h,'typed article bytes');old=d.execute('select language,word,pos,raw_sha256,payload from article where edition=? and line=?',(ed,line)).fetchone()
   if old:check(old==(l,w,p,h,raw),'article overlap differs')
   else:d.execute('insert into article values (?,?,?,?,?,?,?)',(ed,line,l,w,p,h,raw))
  d.execute("insert into article_link select 'W:'||seed_edition||':'||seed_line||':'||edition||':'||line,edition,line,channel,source_slot from src.typed_link order by seed_edition,seed_line,edition,line,channel,source_slot")
  for e,n,raw in d.execute('select edition,line,payload from article order by edition,line'):
   x=json.loads(raw)
   d.executemany('insert into reading values (?,?,?,?,?,?,?)',((rd_id(e,n,i),e,n,i,classify(x,s),canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))))
  d.execute('insert into candidate_reading select distinct a.candidate,r.id from article_link a join reading r using(edition,line) order by a.candidate,r.id')
  for a in spec['alignments']:
   u=d.execute('select language,form,gloss from src.unit where id=?',(a['unit'],)).fetchone();p=d.execute('select form,meaning,kind from prior.plan where element_id=?',(a['element_id'],)).fetchone();check(u==tuple(a['native']) and p==tuple(a['plan']),'target alignment changed');check(a['rationale'] and a['sources'],'target proof');d.execute('insert into alignment values (?,?,?,?,?,?)',(a['unit'],a['element_id'],p[1],p[2],u[2],canon(a)))
  for r in spec['reviews']:
   k=(r['unit'],r['element_id'],r['candidate'],rd_id(r['edition'],r['line'],r['slot'])); a=d.execute('select c.unit,a.language,a.word,a.pos,a.raw_sha256,r.glosses,r.reading_status,a.payload from candidate_reading cr join candidate c on c.id=cr.candidate join reading r on r.id=cr.reading_id join article a using(edition,line) where cr.candidate=? and cr.reading_id=?',k[2:]).fetchone();check(a is not None and a[:6]==(r['unit'],r['language'],r['lemma'],r['pos'],r['raw_sha256'],canon(r['glosses'])),'review source scope');check(a[6]=='unmarked_reading','review is not a lexical reading');x=json.loads(a[7]);check(r['etymology_text'] in x.get('etymology_texts',[]),'review etymology changed');check(r['decision'] in ('admissible_documentary_reading','excluded_documentary_reading','deferred_conflicting_evidence') and r['semantic_rationale'] and r['formal_rationale'],'review proof missing');d.execute('insert into documentary_decision values (?,?,?,?,?,?)',(*k,r['decision'],canon(r)))
  d.executemany('insert into meta values (?,?)',[('input_pins',canon(PINS)),('review_sha256',sha(review)),('code_sha256',sha(Path(__file__))),('canonical_memberships','none: prior normative acceptance, head and sense identity not inferred')])
 # Exact scope lookup negative controls: no automatic use for another family, unit, candidate or reading.
 controls=0
 for row in d.execute('select unit,element_id,candidate,reading_id,status from documentary_decision order by unit,element_id,candidate,reading_id'):
  k=row[:4];check(d.execute('select status from documentary_decision where unit=? and element_id=? and candidate=? and reading_id=?',k).fetchone()==(row[4],),'lookup')
  for i in range(4):
   bad=list(k);bad[i]+=':other';check(d.execute('select 1 from documentary_decision where unit=? and element_id=? and candidate=? and reading_id=?',bad).fetchone() is None,'scope spillover');controls+=1
  for rid, in d.execute('select reading_id from candidate_reading where candidate=? and reading_id<>?',(k[2],k[3])):
   # A separately reviewed reading is allowed, but never inherit this reading's decision.
   actual=d.execute('select payload from documentary_decision where unit=? and element_id=? and candidate=? and reading_id=?',(*k[:3],rid)).fetchone()
   if actual:
    z=json.loads(actual[0]);check(rd_id(z['edition'],z['line'],z['slot'])==rid,'scope reuse')
   controls+=1
 # All original reading payloads and article links must survive, even when inadmissible or unreviewed.
 for e in ('ru','de'):
  check(not d.execute(f'select line,slot,payload from src.{e}_reading except select line,slot,payload from reading where edition=?',(e,)).fetchone(),'native reading lost')
  check(not d.execute(f'select candidate,line,channel from src.{e}_link except select candidate,line,channel from article_link where edition=? and source_slot=-1',(e,)).fetchone(),'native link lost')
 check(not d.execute("select 'W:'||seed_edition||':'||seed_line||':'||edition||':'||line,edition,line,channel,source_slot from src.typed_link except select * from article_link").fetchone(),'typed link lost')
 check(d.execute('pragma main.integrity_check').fetchall()==[('ok',)] and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');counts={t:d.execute('select count(*) from '+t).fetchone()[0] for t in ('article','reading','candidate','article_link','candidate_reading','alignment','documentary_decision')};check(counts['candidate']==43026,'candidate loss');by_status=dict(d.execute('select reading_status,count(*) from reading group by reading_status'));by_language=list(d.execute('select c.language,count(distinct c.id),count(cr.reading_id),count(distinct case when r.reading_status=\'unmarked_reading\' then c.id end) from candidate c left join candidate_reading cr on c.id=cr.candidate left join reading r on cr.reading_id=r.id group by c.language order by c.language'));dec=dict(d.execute('select status,count(*) from documentary_decision group by status'));aligned=list(d.execute('select unit,element_id,count(*),sum(native_readings),sum(reviewed_readings),sum(native_readings=0),sum(reviewed_readings>0) from aligned_candidate_review group by unit,element_id order by unit,element_id'));d.close();os.replace(part,target)
 result={'schema':'stage62-reading-evidence/1','pins':PINS,'review_sha256':sha(review),'database_sha256':sha(target),'database_bytes':target.stat().st_size,'counts':counts,'reading_status':by_status,'language_counts':by_language,'documentary_decisions':dec,'aligned_unit_coverage':aligned,'scope_controls':controls,'new_canonical_memberships':0,'scientific_acceptance':False,'seconds':time.monotonic()-start};(out/'report.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':run(*map(Path,sys.argv[1:5]))
