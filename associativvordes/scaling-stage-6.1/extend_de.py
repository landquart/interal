#!/usr/bin/env python3
"""Add exact German edition readings and owner locator to immutable RU overlay."""
import collections,gzip,hashlib,json,os,re,resource,shutil,sqlite3,sys,time,unicodedata
from pathlib import Path
from compile_readings import sha,canon,check
PINS={'original':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','de_index':'fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443','ru_readings':'c5811b50c1b026ee339aecd125b397deef5a625dff1617b20931a4d6407672c8','source_store':'8ae0486ff1b17ea8c4b28fbc258e5e88789b5f4ff6f5298f4186f1503ed9ac7e'}
def sid(line,slot):return f'wiki:de:{PINS["original"]}:{line}:s{slot}'
def scalar(d,q):return d.execute(q).fetchone()[0]
def run(original,index,ru,store,out):
 start=time.monotonic()
 for k,p in [('original',original),('de_index',index),('ru_readings',ru),('source_store',store)]:check(sha(p)==PINS[k],k+' hash')
 identity={'sources':PINS,'code':sha(Path(__file__))};out.mkdir(parents=True,exist_ok=True);target=out/'readings.sqlite';part=out/'readings.partial.sqlite';report=out/'report.json';pending=out/'report.partial'
 if target.exists() or pending.exists():
  rp=report if report.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==identity and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,report)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 check(not part.exists(),'incomplete build; retain and use fresh output')
 shutil.copyfile(ru,part);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');g=sqlite3.connect(f'file:{index}?mode=ro',uri=True);s=sqlite3.connect(f'file:{store}?mode=ro',uri=True)
 d.executescript('''CREATE TABLE de_article(line INTEGER PRIMARY KEY,language TEXT,word TEXT,pos TEXT,raw_sha256 TEXT,offset INTEGER,length INTEGER,payload BLOB);CREATE TABLE de_reading(id TEXT PRIMARY KEY,line INTEGER REFERENCES de_article(line),slot INTEGER,glosses TEXT,payload TEXT,UNIQUE(line,slot));CREATE TABLE de_evidence(line INTEGER REFERENCES de_article(line),field TEXT,slot INTEGER,payload TEXT,PRIMARY KEY(line,field,slot)) WITHOUT ROWID;CREATE TABLE de_candidate_reading(anchor TEXT,native_id TEXT,reading_id TEXT REFERENCES de_reading(id),channel TEXT,PRIMARY KEY(anchor,native_id,reading_id,channel)) WITHOUT ROWID;CREATE TABLE de_zero_senses(anchor TEXT,native_id TEXT,line INTEGER REFERENCES de_article(line),channel TEXT,PRIMARY KEY(anchor,native_id,line,channel)) WITHOUT ROWID;CREATE TABLE de_owner_reading(task_id TEXT REFERENCES owner_task(id),reading_id TEXT REFERENCES de_reading(id),status TEXT,PRIMARY KEY(task_id,reading_id)) WITHOUT ROWID;CREATE TABLE de_meta(k TEXT PRIMARY KEY,v TEXT);CREATE VIEW all_reading AS SELECT 'ru' edition,* FROM reading UNION ALL SELECT 'de' edition,* FROM de_reading;CREATE VIEW all_candidate_reading AS SELECT 'ru' edition,* FROM candidate_reading UNION ALL SELECT 'de' edition,* FROM de_candidate_reading;CREATE VIEW all_owner_reading AS SELECT 'ru' edition,* FROM owner_reading UNION ALL SELECT 'de' edition,* FROM de_owner_reading;''')
 raw=dict(g.execute('select line,payload from matched_raw'));check(len(raw)==2529,'matched source records')
 tasks=list(d.execute('select id,family,target,language,lemma,decision,locator,gloss,status from owner_task order by id'));extra={line for _,_,_,l,w,*_ in tasks for line, in g.execute('select line from record where language=? and word=?',(l,w))}-raw.keys()
 with gzip.open(original,'rb') as f:
  for line,o,b in sorted((line,*g.execute('select offset,length from record where line=?',(line,)).fetchone()) for line in extra):f.seek(o);raw[line]=f.read(b)
 fields=('etymology_links','etymology_texts','etymology_templates','derived','forms','related','descendants','synonyms','antonyms','hypernyms','hyponyms')
 with d:
  d.execute('insert into de_meta values (?,?)',('identity',canon(identity)))
  for line,b in sorted(raw.items()):
   x=json.loads(b);l,w,p,n,h,o,size=g.execute('select language,word,pos,sense_slots,raw_sha256,offset,length from record where line=?',(line,)).fetchone();check((x.get('lang_code'),unicodedata.normalize('NFC',x['word']),x.get('pos'),len(x.get('senses',[])),hashlib.sha256(b).hexdigest(),len(b))==(l,w,p,n,h,size),'raw identity')
   d.execute('insert into de_article values (?,?,?,?,?,?,?,?)',(line,l,w,p,h,o,size,b))
   for i,y in enumerate(x.get('senses',[])):d.execute('insert into de_reading values (?,?,?,?,?)',(sid(line,i),line,i,canon(y.get('glosses',[])),canon(y)))
   for k in fields:
    for i,y in enumerate(x.get(k,[])):d.execute('insert into de_evidence values (?,?,?,?)',(line,k,i,canon(y)))
  for a,i,line,c in g.execute('select anchor,native_id,line,channel from link'):
   rr=d.execute('select id from de_reading where line=? order by slot',(line,)).fetchall()
   if rr:d.executemany('insert into de_candidate_reading values (?,?,?,?)',((a,i,r,c) for r, in rr))
   else:d.execute('insert into de_zero_senses values (?,?,?,?)',(a,i,line,c))
  for task,family,meaning,l,w,decision,locator,gloss,prior in tasks:
   m=re.fullmatch(r'DE:(\d+) (\w+) s(\d+)',locator or '');exact=None
   if m:
    r=d.execute('select de_reading.id,glosses,language,word,pos from de_reading join de_article using(line) where line=? and slot=?',(int(m[1]),int(m[3]))).fetchone();check(r is not None and r[2:]==(l,w,m[2]) and gloss in json.loads(r[1]),'exact owner locator');exact=r[0];check(prior=='source_unavailable','unexpected prior scope');d.execute("update owner_task set status='bound_native_reading' where id=?",(task,))
   for r, in d.execute('select de_reading.id from de_reading join de_article using(line) where language=? and word=? order by line,slot',(l,w)):d.execute('insert into de_owner_reading values (?,?,?)',(task,r,'exact_owner_scope' if r==exact else 'alternative_not_adjudicated'))
 expected=set(g.execute('select anchor,native_id,line,channel from link'));actual=set(d.execute('select distinct anchor,native_id,line,channel from de_candidate_reading join de_reading on de_reading.id=de_candidate_reading.reading_id union select * from de_zero_senses'));check(expected==actual,'lost source link')
 check(not d.execute('pragma foreign_key_check').fetchall() and d.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity')
 for name in ('article','reading','evidence','candidate_reading','zero_senses','heading','frozen_plan','owner_reading','owner_register'):
  d.execute('attach database ? as prior',(f'file:{ru}?mode=ro',));check(not d.execute(f'select 1 from (select * from {name} except select * from prior.{name}) limit 1').fetchone() and not d.execute(f'select 1 from (select * from prior.{name} except select * from {name}) limit 1').fetchone(),'RU loss '+name);d.execute('detach database prior')
 def keys(db,table):return set(db.execute('select distinct anchor,native_id from '+table))
 R=keys(d,'candidate_reading');D=keys(d,'de_candidate_reading');G=keys(s,'glemm_link');V=keys(s,'graph_vasmer_link');universe={(a,i):l for a,i,l in s.execute('select anchor,native_id,language from native_candidate')}
 check(R|D|G|V<=universe.keys(),'candidate universe')
 cov={}
 for l in sorted(set(universe.values())):
  L={k for k,v in universe.items() if v==l};cov[l]=[len(L),len(L&R),len(L&D),len(L&(R|D)),len(L&G),len(L&V),len(L&(R|D|G|V))]
 counts={k:scalar(d,'select count(*) from '+k) for k in ('de_article','de_reading','de_evidence','de_candidate_reading','de_zero_senses','de_owner_reading','all_reading','all_candidate_reading','all_owner_reading')};status=dict(d.execute('select status,count(*) from owner_task group by status'));check(status=={'bound_native_reading':8,'scope_unaligned':8},'owner status');exact=dict(d.execute("select decision,count(*) from owner_task where status='bound_native_reading' group by decision"));check(exact=={'exclude':5,'include':3},'exact owner')
 # Exercise exact owner decision scope across both editions, not other senses/words/families.
 def decide(f,t,l,w,r):return d.execute("select owner_task.id,decision from owner_task join all_owner_reading on owner_task.id=all_owner_reading.task_id where family=? and target=? and language=? and lemma=? and reading_id=? and all_owner_reading.status='exact_owner_scope'",(f,t,l,w,r)).fetchall()
 n=alt=controls=0
 for task,f,t,l,w,decision,r,st in d.execute('select owner_task.id,family,target,language,lemma,decision,reading_id,all_owner_reading.status from owner_task join all_owner_reading on owner_task.id=all_owner_reading.task_id'):
  if st=='exact_owner_scope':check(decide(f,t,l,w,r)==[(task,decision)],'exact scope');n+=1
  else:check(not decide(f,t,l,w,r),'alternative');alt+=1
  for v in [(f+'#other',t,l,w,r),(f,t+'#other',l,w,r),(f,t,l+'#other',w,r),(f,t,l,w+'#other',r),(f,t,l,w,r+'#other')]:check(not decide(*v),'spillover');controls+=1
 check(n==8,'bound count');d.close();g.close();s.close()
 r={'schema':'stage61-dual-edition-reading-overlay/1','identity':identity,'counts':counts,'coverage_columns':['candidates','ru_wiki','de_wiki','either_wiki','glemm','vasmer','any_source'],'coverage':cov,'coverage_total':[sum(v[i] for v in cov.values()) for i in range(7)],'owner_statuses':status,'exact_owner_decisions':exact,'tests':{'ru_tables_bidirectionally_identical':True,'all_de_candidate_article_links_preserved':True,'scope_spillover_negative_controls':controls,'alternative_readings_not_adjudicated':alt,'foreign_key_errors':0},'database_sha256':sha(part),'database_bytes':part.stat().st_size,'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'new_automatic_memberships':0,'scientific_acceptance':False,'stage61_complete':False}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,report);print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:6]))
