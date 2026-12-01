#!/usr/bin/env python3
"""Compile exact source-native sense proposals and already-adjudicated owner scopes."""
import base64,csv,gzip,hashlib,io,json,lzma,os,re,resource,sqlite3,sys,time,unicodedata,xml.etree.ElementTree as ET,zipfile
from pathlib import Path
PINS={'store':'8ae0486ff1b17ea8c4b28fbc258e5e88789b5f4ff6f5298f4186f1503ed9ac7e','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','registry':'5ee25321c63f078effe948b4fb991586ef7c46b41d27240d1869d4d6bdef835b','frozen':'8947e4c85dae4095066614d02023606b751014685c363050fd3521f10e4e685d'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def scalar(d,q):return d.execute(q).fetchone()[0]
def sid(line,slot):return f'wiki:ru:{PINS["ru"]}:{line}:s{slot}'
def run(store,ru,registry,frozen,owner,out):
 t=time.monotonic()
 for k,p in [('store',store),('ru',ru),('registry',registry),('frozen',frozen)]:check(sha(p)==PINS[k],k+' input hash')
 src=json.loads(owner.read_text());tasks=[dict(zip(src['columns'],r)) for r in src['rows']];check(len(tasks)==len({r['id'] for r in tasks})==16,'owner tasks')
 identity={'sources':PINS,'owner':sha(owner),'code':sha(Path(__file__))};out.mkdir(parents=True,exist_ok=True);target=out/'readings.sqlite';part=out/'readings.partial.sqlite';report=out/'report.json';pending=out/'report.partial'
 if target.exists() or pending.exists():
  rp=report if report.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==identity and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,report)
  print(canon({'resumed':True,'seconds':time.monotonic()-t}));return
 check(not part.exists(),'incomplete run: preserve and use a fresh directory')
 s=sqlite3.connect(f'file:{store}?mode=ro',uri=True);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE article(line INTEGER PRIMARY KEY,language TEXT,word TEXT,pos TEXT,raw_sha256 TEXT,offset INTEGER,length INTEGER,payload BLOB);CREATE TABLE reading(id TEXT PRIMARY KEY,line INTEGER REFERENCES article(line),slot INTEGER,glosses TEXT,payload TEXT,UNIQUE(line,slot));CREATE TABLE evidence(line INTEGER REFERENCES article(line),field TEXT,slot INTEGER,payload TEXT,PRIMARY KEY(line,field,slot)) WITHOUT ROWID;CREATE TABLE candidate_reading(anchor TEXT,native_id TEXT,reading_id TEXT REFERENCES reading(id),channel TEXT,PRIMARY KEY(anchor,native_id,reading_id,channel)) WITHOUT ROWID;CREATE TABLE zero_senses(anchor TEXT,native_id TEXT,line INTEGER REFERENCES article(line),channel TEXT,PRIMARY KEY(anchor,native_id,line,channel)) WITHOUT ROWID;CREATE TABLE heading(ordinal INTEGER PRIMARY KEY,form TEXT UNIQUE,target TEXT,kind TEXT,existing_element_id TEXT);CREATE TABLE frozen_plan(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE owner_task(id TEXT PRIMARY KEY,family TEXT,target TEXT,language TEXT,lemma TEXT,decision TEXT,locator TEXT,gloss TEXT,status TEXT);CREATE TABLE owner_reading(task_id TEXT REFERENCES owner_task(id),reading_id TEXT REFERENCES reading(id),status TEXT,PRIMARY KEY(task_id,reading_id)) WITHOUT ROWID;CREATE TABLE owner_register(task_id TEXT REFERENCES owner_task(id),register_id TEXT,payload TEXT,PRIMARY KEY(task_id,register_id)) WITHOUT ROWID;''')
 with zipfile.ZipFile(frozen) as z:plans=json.loads(z.read('index.json'))['plans'];check(len(plans)==24,'plans')
 with zipfile.ZipFile(registry) as z:
  ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};doc=ET.fromstring(z.read('word/document.xml'));headings=[]
  for p in doc.findall('w:body/w:p',ns):
   style=p.find('w:pPr/w:pStyle',ns)
   if style is None or style.get('{'+ns['w']+'}val')!='Heading1':continue
   m=re.fullmatch(r'(\d+)\. (.+?) — (.+)',''.join(x.text or '' for x in p.findall('.//w:t',ns)))
   if m:headings.append((int(m[1]),m[2],m[3]))
  check(len(headings)==len({x[1] for x in headings})==180 and [x[0] for x in headings]==list(range(1,181)),'headings')
  # Existing member rows are used solely for archival owner-task crosswalk, not for proposal retrieval or independent evaluation.
  x=next(x for x in ET.fromstring(z.read('customXml/interal_review10.xml')) if x.get('name')=='registry_review13.tsv');raw=lzma.decompress(base64.b64decode(x.text));check(hashlib.sha256(raw).hexdigest()==x.get('sha256')=='3a9bbad2d473b9d7a05c28710cddeabec7da2e3d89e24bb957d45a0ed8fb774c','registry payload');reg=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter='\t'));check(len(reg)==12890,'registry rows')
 with d:
  d.execute('insert into meta values (?,?)',('identity',canon(identity)))
  for p in plans:d.execute('insert into frozen_plan values (?,?)',(p['elementId'],canon(p)))
  for n,f,g in headings:
   hits=[p for p in plans if p['form']==f and p['meaning']==g];p=hits[0] if len(hits)==1 else None;d.execute('insert into heading values (?,?,?,?,?)',(n,f,g,p['kind'] if p else None,p['elementId'] if p else None))
  for x in tasks:check(dict((f,g) for n,f,g in headings)[x['family']]==x['target'],'owner target')
 raws=dict(s.execute('select line,payload from wiki_matched_raw'));check(len(raws)==4571,'raw candidate articles')
 extra={line for x in tasks for line, in s.execute('select line from wiki_record where language=? and word=?',(x['language'],x['lemma']))}-raws.keys()
 # Re-extract only required exact records from the original locked archive, using its verified byte offsets.
 with gzip.open(ru,'rb') as f:
  for line,offset,length in sorted((line,*s.execute('select offset,length from wiki_record where line=?',(line,)).fetchone()) for line in extra):
   f.seek(offset);raws[line]=f.read(length)
 fields=('etymology_links','etymology_texts','etymology_templates','derived','forms','related','descendants','synonyms','antonyms','hypernyms','hyponyms')
 with d:
  for line,raw in sorted(raws.items()):
   r=json.loads(raw);l,w,p,n,h,o,b=s.execute('select language,word,pos,sense_slots,raw_sha256,offset,length from wiki_record where line=?',(line,)).fetchone();check((r.get('lang_code'),unicodedata.normalize('NFC',r['word']),r.get('pos'),len(r.get('senses',[])),hashlib.sha256(raw).hexdigest(),len(raw))==(l,w,p,n,h,b),'raw record identity')
   d.execute('insert into article values (?,?,?,?,?,?,?,?)',(line,l,w,p,h,o,b,raw))
   for i,x in enumerate(r.get('senses',[])):d.execute('insert into reading values (?,?,?,?,?)',(sid(line,i),line,i,canon(x.get('glosses',[])),canon(x)))
   for k in fields:
    for i,x in enumerate(r.get(k,[])):d.execute('insert into evidence values (?,?,?,?)',(line,k,i,canon(x)))
  for a,i,line,c in s.execute('select anchor,native_id,line,channel from wiki_link'):
   rr=d.execute('select id from reading where line=? order by slot',(line,)).fetchall()
   if rr:d.executemany('insert into candidate_reading values (?,?,?,?)',((a,i,r,c) for r, in rr))
   else:d.execute('insert into zero_senses values (?,?,?,?)',(a,i,line,c))
  for x in tasks:
   loc=x['locator'];m=re.fullmatch(r'(RU|DE):(\d+) (\w+) s(\d+)',loc) if loc else None;exact=None
   if m and m[1]=='RU':
    row=d.execute('select reading.id,glosses,language,word,pos from reading join article using(line) where line=? and slot=?',(int(m[2]),int(m[4]))).fetchone();check(row is not None and row[2:]==(x['language'],x['lemma'],m[3]) and x['gloss'] in json.loads(row[1]),'owner locator/gloss '+x['id']);exact=row[0]
   status='bound_native_reading' if exact else 'source_unavailable' if m else 'scope_unaligned'
   d.execute('insert into owner_task values (?,?,?,?,?,?,?,?,?)',(x['id'],x['family'],x['target'],x['language'],x['lemma'],x['decision'],loc,x['gloss'],status))
   for r, in d.execute('select reading.id from reading join article using(line) where language=? and word=? order by line,slot',(x['language'],x['lemma'])):d.execute('insert into owner_reading values (?,?,?)',(x['id'],r,'exact_owner_scope' if r==exact else 'alternative_not_adjudicated'))
   for r in reg:
    if (r['family'],r['language'],r['word'])==(x['family'],x['language'],x['lemma']):d.execute('insert into owner_register values (?,?,?)',(x['id'],r['id'],canon({k:r[k] for k in ('id','family','language','word','pos','sense','formal_chain','semantic_chain','sources','current_status')})))
 check(not d.execute('pragma foreign_key_check').fetchall() and d.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity')
 expected=set(s.execute('select anchor,native_id,line,channel from wiki_link'));actual=set(d.execute('select distinct anchor,native_id,line,channel from candidate_reading join reading on reading.id=candidate_reading.reading_id union select * from zero_senses'));check(actual==expected,'candidate link loss')
 counts={k:scalar(d,'select count(*) from '+k) for k in ('article','reading','evidence','candidate_reading','zero_senses','heading','frozen_plan','owner_task','owner_reading','owner_register')};bylang={l:[n,m] for l,n,m in d.execute('select language,count(distinct article.line),count(reading.id) from article left join reading using(line) group by language')};statuses=dict(d.execute('select status,count(*) from owner_task group by status'));bound=dict(d.execute("select decision,count(*) from owner_task where status='bound_native_reading' group by decision"));check(bound=={'exclude':4,'include':3},'binding count');typed=scalar(d,'select count(*) from heading where kind is not null');covered=scalar(d,'select count(*) from (select distinct anchor,native_id from candidate_reading)');bindings=[dict(zip(('id','family','language','lemma','decision','status','exact_reading'),x)) for x in d.execute("select t.id,t.family,t.language,t.lemma,t.decision,t.status,r.reading_id from owner_task t left join owner_reading r on r.task_id=t.id and r.status='exact_owner_scope' order by t.id")];d.close();s.close()
 result={'schema':'stage61-reading-compiler/1','identity':identity,'counts':counts,'article_reading_counts_by_language':bylang,'sample_candidates_with_reading_proposals':covered,'owner_statuses':statuses,'exact_owner_reading_decisions':bound,'owner_bindings':bindings,'exact_heading_form_meaning_typed_matches':typed,'source_native_readings_not_canonical_senses':True,'new_automatic_memberships':0,'independent_quality':None,'global_normative_denominator':None,'scientific_acceptance':False,'production_changed':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_bytes':part.stat().st_size,'database_sha256':sha(part)}
 with pending.open('w') as f:f.write(canon(result)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,report);print(canon(result))
if __name__=='__main__':run(*map(Path,sys.argv[1:7]))
