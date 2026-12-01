"""Streaming, source-native GLeMM store. Morphological proposals, not memberships."""
import argparse,bz2,hashlib,io,json,os,pathlib,resource,sqlite3,time,unicodedata,zipfile
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
SCHEMA=1

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(s):return unicodedata.normalize('NFC',s)
def run(archive,out,report):
 start=time.monotonic();archive=pathlib.Path(archive);out=pathlib.Path(out);report=pathlib.Path(report)
 if digest(archive)!=PIN:raise ValueError('archive hash mismatch')
 db=sqlite3.connect(out)
 db.executescript('''PRAGMA cache_size=-32768;PRAGMA synchronous=FULL;PRAGMA foreign_keys=ON;
 CREATE TABLE IF NOT EXISTS metadata(k TEXT PRIMARY KEY,v TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS source(id TEXT PRIMARY KEY,language TEXT NOT NULL,kind TEXT NOT NULL,pin TEXT NOT NULL,header BLOB NOT NULL,physical_rows INTEGER NOT NULL,malformed INTEGER NOT NULL,decoded_sha256 TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS observation(source_id TEXT NOT NULL,line INTEGER NOT NULL,language TEXT NOT NULL,lemma1 TEXT,cat1 TEXT,lemma2 TEXT,cat2 TEXT,raw BLOB NOT NULL,PRIMARY KEY(source_id,line)) WITHOUT ROWID;''')
 key=canon({'schema':SCHEMA,'archive':PIN});old=db.execute("SELECT v FROM metadata WHERE k='input'").fetchone()
 if old and old[0]!=key:raise ValueError('incompatible checkpoint')
 db.execute('INSERT OR IGNORE INTO metadata VALUES (?,?)',('input',key));db.commit()
 load_time=time.monotonic()-start;files=[];skipped=0
 with zipfile.ZipFile(archive) as z:
  lock=json.loads(z.read('source-lock.json'))
  entries=sorted(lock['artifacts'],key=lambda x:x['id']);assert len(entries)==12
  for e in entries:
   t=time.monotonic();sid=e['id'];lang=LANG[e['language']];data=z.read(e['path']);assert len(data)==e['bytes'] and hashlib.sha256(data).hexdigest()==e['sha256'];kind=e['format'];prior=db.execute('SELECT physical_rows,malformed,decoded_sha256,pin FROM source WHERE id=?',(sid,)).fetchone()
   if prior:
    assert prior[3]==e['sha256'];assert db.execute('SELECT count(*) FROM observation WHERE source_id=?',(sid,)).fetchone()[0]==prior[0];skipped+=1;files.append({'id':sid,'language':lang,'rows':prior[0],'malformed':prior[1],'decodedSHA256':prior[2],'seconds':time.monotonic()-t,'resumed':True});continue
   h=hashlib.sha256();rows=malformed=0;batch=[]
   with bz2.BZ2File(io.BytesIO(data)) as f,db:
    header=f.readline();h.update(header);fields=header.rstrip(b'\r\n').split(b'\t');assert fields[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'];width=len(fields)
    for line,raw in enumerate(f,2):
     h.update(raw);rows+=1;parts=raw.rstrip(b'\r\n').split(b'\t')
     if len(parts)!=width:
      malformed+=1;parts=[None]*4
     else:
      try:parts=[nfc(x.decode('utf-8')) for x in parts[:4]]
      except UnicodeDecodeError:malformed+=1;parts=[None]*4
     batch.append((sid,line,lang,*parts,raw))
     if len(batch)>=10000:db.executemany('INSERT INTO observation VALUES (?,?,?,?,?,?,?,?)',batch);batch.clear()
    if batch:db.executemany('INSERT INTO observation VALUES (?,?,?,?,?,?,?,?)',batch)
    db.execute('INSERT INTO source VALUES (?,?,?,?,?,?,?,?)',(sid,lang,kind,e['sha256'],header,rows,malformed,h.hexdigest()))
   files.append({'id':sid,'language':lang,'rows':rows,'malformed':malformed,'decodedSHA256':h.hexdigest(),'seconds':time.monotonic()-t,'resumed':False})
   print(sid,rows,round(time.monotonic()-t,3),flush=True)
 t=time.monotonic()
 db.executescript('CREATE INDEX IF NOT EXISTS observation_left ON observation(language,lemma1,cat1); CREATE INDEX IF NOT EXISTS observation_right ON observation(language,lemma2,cat2);');index_time=time.monotonic()-t
 t=time.monotonic();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
 # Recompute the raw source stream against stored native row locators. Counts alone
 # cannot detect silent replacement of an existing payload or index key.
 with zipfile.ZipFile(archive) as z:
  for e in entries:
   sid=e['id'];lang=LANG[e['language']];stored=db.execute('SELECT line,language,lemma1,cat1,lemma2,cat2,raw FROM observation WHERE source_id=? ORDER BY line',(sid,))
   with z.open(e['path']) as stream,bz2.BZ2File(stream) as f:
    header=f.readline();meta=db.execute('SELECT header,decoded_sha256 FROM source WHERE id=?',(sid,)).fetchone();assert header==meta[0];h=hashlib.sha256(header);width=len(header.rstrip(b'\r\n').split(b'\t'))
    for line,raw in enumerate(f,2):
     h.update(raw);parts=raw.rstrip(b'\r\n').split(b'\t')
     if len(parts)!=width:parts=[None]*4
     else:
      try:parts=[nfc(x.decode('utf-8')) for x in parts[:4]]
      except UnicodeDecodeError:parts=[None]*4
     if stored.fetchone()!=(line,lang,*parts,raw):raise ValueError('native observation mismatch: '+sid+':'+str(line))
    if stored.fetchone() is not None or h.hexdigest()!=meta[1]:raise ValueError('native stream mismatch: '+sid)
 counts=dict(db.execute('SELECT language,sum(physical_rows) FROM source GROUP BY language'));assert len(counts)==6
 total=db.execute('SELECT count(*) FROM observation').fetchone()[0];assert total==sum(counts.values());assert db.execute('SELECT count(*) FROM source').fetchone()[0]==12
 bad=sum(x['malformed'] for x in files)
 # Distinct carriers, NOT lexemes or senses. Preserve both endpoints and original POS.
 carriers=dict(db.execute('SELECT language,count(*) FROM (SELECT language,lemma1 AS lemma,cat1 AS pos FROM observation WHERE lemma1 IS NOT NULL UNION SELECT language,lemma2,cat2 FROM observation WHERE lemma2 IS NOT NULL) GROUP BY language'))
 audit_time=time.monotonic()-t;db.close()
 result={'schema':'stage61-glemm-census/1','archiveSHA256':PIN,'sourceRevision':'395020177a96a81177582fb59664509ff015f934','allSourceFiles':12,'rawRows':total,'byLanguage':counts,'malformedRowsPreserved':bad,'distinctSpellingPOSCarriersByLanguage':carriers,'carriersAreNotLexemesOrHeads':True,'sourceRowsAreNotIndependentRelations':True,'files':files,'skippedFiles':skipped,'setupSeconds':load_time,'indexSeconds':index_time,'auditSeconds':audit_time,'wallSeconds':time.monotonic()-start,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'outputBytes':out.stat().st_size,'rawAndLookupFieldsReplayed':True,'membershipPromotions':0,'productionChanged':False}
 tmp=report.with_suffix('.partial');tmp.write_text(canon(result)+'\n');os.replace(tmp,report);print(canon(result),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('output');p.add_argument('report');a=p.parse_args();run(a.archive,a.output,a.report)
