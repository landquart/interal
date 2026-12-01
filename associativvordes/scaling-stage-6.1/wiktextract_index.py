#!/usr/bin/env python3
"""Index pinned Wiktextract records; spelling links are unassessed proposals."""
import collections,gzip,hashlib,json,os,resource,sqlite3,sys,time,unicodedata
from pathlib import Path
PINS={'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da':'ru','3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe':'de'}
NATIVE='f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104'
LANGS={'en','de','fr','es','it','ru'}
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè')); RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def run(archive,native,out):
 t=time.monotonic();pin=sha(archive);edition=PINS[pin];assert sha(native)==NATIVE
 out.mkdir(parents=True,exist_ok=True);target=out/'wiktextract.sqlite';partial=out/'wiktextract.partial.sqlite';receipt=out/'report.json';pending=out/'report.partial'
 identity=canon({'archive':pin,'native':NATIVE,'code':sha(Path(__file__))})
 if target.exists() or pending.exists():
  rp=receipt if receipt.exists() else pending;r=json.loads(rp.read_text());dbpath=target if target.exists() else partial
  if r['identity']!=json.loads(identity) or sha(dbpath)!=r['database_sha256']:raise ValueError('published checkpoint mismatch')
  if dbpath==partial:os.replace(partial,target)
  if rp==pending:os.replace(pending,receipt)
  print(canon({'resumed':True,'seconds':time.monotonic()-t}));return
 lookup=collections.defaultdict(list)
 with sqlite3.connect(f'file:{native}?mode=ro',uri=True) as n:
  for a,i,l,w in n.execute('select anchor,native_id,language,form from candidate'):lookup[l,unicodedata.normalize('NFC',w)].append((a,i))
 d=sqlite3.connect(partial);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL); CREATE TABLE IF NOT EXISTS record(line INTEGER PRIMARY KEY,offset INTEGER,length INTEGER,language TEXT,word TEXT,pos TEXT,sense_slots INTEGER,raw_sha256 TEXT,etym_links INTEGER,derived INTEGER,forms INTEGER); CREATE TABLE IF NOT EXISTS matched_raw(line INTEGER PRIMARY KEY REFERENCES record(line),payload BLOB NOT NULL); CREATE TABLE IF NOT EXISTS link(anchor TEXT,native_id TEXT,line INTEGER REFERENCES matched_raw(line),channel TEXT,PRIMARY KEY(anchor,native_id,line,channel)) WITHOUT ROWID; CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY CHECK(id=1),line INTEGER,offset INTEGER,other INTEGER);''')
 old=d.execute("select v from meta where k='identity'").fetchone()
 if old and old[0]!=identity:raise ValueError('incompatible checkpoint')
 d.execute('insert or ignore into meta values (?,?)',('identity',identity));d.execute('insert or ignore into checkpoint values (1,0,0,0)');d.commit()
 line,offset,other=d.execute('select line,offset,other from checkpoint').fetchone();resumed=line;batch=[];raws=[];links=[]
 def flush():
  with d:
   d.executemany('insert into record values (?,?,?,?,?,?,?,?,?,?,?)',batch);d.executemany('insert into matched_raw values (?,?)',raws);d.executemany('insert into link values (?,?,?,?)',links);d.execute('update checkpoint set line=?,offset=?,other=? where id=1',(line,offset,other))
  batch.clear();raws.clear();links.clear()
 with gzip.open(archive,'rb') as f:
  f.seek(offset)
  for raw in f:
   line+=1;start=offset;offset+=len(raw);r=json.loads(raw);l=r.get('lang_code');w=r.get('word')
   if l not in LANGS or not isinstance(w,str):other+=1
   else:
    w=unicodedata.normalize('NFC',w);batch.append((line,start,len(raw),l,w,r.get('pos'),len(r.get('senses',[])),hashlib.sha256(raw).hexdigest(),len(r.get('etymology_links',[])),len(r.get('derived',[])),len(r.get('forms',[]))))
    pairs=[(a,i,'exact') for a,i in lookup.get((l,w),())]
    if l=='ru' and w and all(c in RU or c in '- ' for c in w):
     p=''.join(RU.get(c,c) for c in w);pairs.extend((a,i,'etymdb_source_transliteration') for a,i in lookup.get((l,p),()))
    if pairs:raws.append((line,raw));links.extend((a,i,line,c) for a,i,c in pairs)
   if line%50000==0:flush()
   if line%500000==0:print('rows',line,flush=True)
  flush()
 scan=time.monotonic()-t;d.execute('create index if not exists by_word on record(language,word,pos)');d.execute('create index if not exists by_link on link(line)');d.commit();assert d.execute('pragma integrity_check').fetchone()[0]=='ok';assert not d.execute('pragma foreign_key_check').fetchall()
 bylang={l:dict(zip(('source_records','sense_slots','etymology_link_slots','derived_slots','form_slots'),rest)) for l,*rest in d.execute('select language,count(*),sum(sense_slots),sum(etym_links),sum(derived),sum(forms) from record group by language')}
 for l,n in d.execute('select language,count(*) from (select distinct language,word,pos from record) group by language'):bylang[l]['spelling_pos_carriers']=n
 for l,n in d.execute('select language,count(*) from record join matched_raw using(line) group by language'):bylang[l]['matched_source_records']=n
 for l,n in d.execute('select language,count(*) from (select distinct language,anchor,native_id from link join record using(line)) group by language'):bylang[l]['matched_candidate_occurrences']=n
 assert sum(v['source_records'] for v in bylang.values())+other==line
 if edition=='ru':assert line==2737018 and {k:v['source_records'] for k,v in bylang.items()}=={'de':95123,'en':72487,'es':16677,'fr':33244,'it':17569,'ru':490093}
 matched=d.execute('select count(*) from matched_raw').fetchone()[0];linkcount=d.execute('select count(*) from link').fetchone()[0];covered=d.execute('select count(*) from (select distinct anchor,native_id from link)').fetchone()[0]
 for h,b in d.execute('select raw_sha256,payload from record join matched_raw using(line)'):assert hashlib.sha256(b).hexdigest()==h
 d.close();r={'schema':'stage61-wiktextract-source-index/1','identity':json.loads(identity),'edition':edition,'physical_rows':line,'other_or_redirect':other,'languages':bylang,'matched_raw_records':matched,'candidate_links':linkcount,'covered_candidate_occurrences':covered,'candidate_universe':9442,'source_bytes':archive.stat().st_size,'database_bytes':partial.stat().st_size,'database_sha256':sha(partial),'resumed_at_line':resumed,'scan_seconds_including_hash':scan,'wall_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'canonical_lexemes':None,'canonical_senses':None,'confirmed_memberships':0,'scientific_acceptance':False}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(partial,target);os.replace(pending,receipt);print(canon(r),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:4]))
