#!/usr/bin/env python3
"""Stream pinned GLeMM rows and retain all source-native matching evidence."""
import bz2,collections,hashlib,json,os,resource,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
from wiktextract_index import sha,canon,NATIVE,RU
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
def run(archive,native,out):
 t=time.monotonic();assert sha(archive)==PIN and sha(native)==NATIVE
 out.mkdir(parents=True,exist_ok=True);target=out/'glemm.sqlite';partial=out/'glemm.partial.sqlite';report=out/'report.json';pending=out/'report.partial'
 identity=canon({'archive':PIN,'native':NATIVE,'code':sha(Path(__file__))})
 if target.exists() or pending.exists():
  rp=report if report.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else partial
  if r['identity']!=json.loads(identity) or sha(db)!=r['database_sha256']:raise ValueError('published checkpoint mismatch')
  if db==partial:os.replace(partial,target)
  if rp==pending:os.replace(pending,report)
  print(canon({'resumed':True,'seconds':time.monotonic()-t}));return
 lookup=collections.defaultdict(list)
 with sqlite3.connect(f'file:{native}?mode=ro',uri=True) as n:
  for a,i,l,w in n.execute('select anchor,native_id,language,form from candidate'):lookup[l,unicodedata.normalize('NFC',w)].append((a,i))
 d=sqlite3.connect(partial);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''create table if not exists meta(k text primary key,v text);create table if not exists source(id text primary key,language text,rows integer,sha256 text,decoded_sha256 text);create table if not exists observation(source_id text,line integer,language text,lemma1 text,pos1 text,lemma2 text,pos2 text,raw blob,primary key(source_id,line)) without rowid;create table if not exists link(anchor text,native_id text,source_id text,line integer,endpoint integer,channel text,primary key(anchor,native_id,source_id,line,endpoint,channel),foreign key(source_id,line) references observation(source_id,line)) without rowid;''')
 old=d.execute("select v from meta where k='identity'").fetchone()
 if old and old[0]!=identity:raise ValueError('incompatible checkpoint')
 d.execute('insert or ignore into meta values (?,?)',('identity',identity));d.commit()
 def matches(l,w):
  out=[(a,i,'exact') for a,i in lookup.get((l,w),())]
  if l=='ru' and w and all(c in RU or c in '- ' for c in w):
   p=''.join(RU.get(c,c) for c in w);out.extend((a,i,'etymdb_source_transliteration') for a,i in lookup.get((l,p),()))
  return out
 with zipfile.ZipFile(archive) as z:
  entries=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);assert len(entries)==12
  for e in entries:
   sid=e['id'];l=LANG[e['language']];data=z.read(e['path']);assert len(data)==e['bytes'] and hashlib.sha256(data).hexdigest()==e['sha256']
   if d.execute('select 1 from source where id=?',(sid,)).fetchone():continue
   with bz2.BZ2File(__import__('io').BytesIO(data)) as f,d:
    header=f.readline();h=hashlib.sha256(header);fields=header.rstrip(b'\r\n').split(b'\t');assert fields[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'];rows=0
    for ln,raw in enumerate(f,2):
     h.update(raw);rows+=1;parts=raw.rstrip(b'\r\n').split(b'\t');assert len(parts)==len(fields);w,p,v,q=[unicodedata.normalize('NFC',x.decode('utf-8')) for x in parts[:4]]
     a=matches(l,w);b=matches(l,v)
     if a or b:
      d.execute('insert into observation values(?,?,?,?,?,?,?,?)',(sid,ln,l,w,p,v,q,raw));d.executemany('insert into link values(?,?,?,?,?,?)',[(x,y,sid,ln,1,c) for x,y,c in a]+[(x,y,sid,ln,2,c) for x,y,c in b])
    d.execute('insert into source values(?,?,?,?,?)',(sid,l,rows,e['sha256'],h.hexdigest()))
   print(sid,rows,flush=True)
 assert d.execute('pragma integrity_check').fetchone()[0]=='ok' and not d.execute('pragma foreign_key_check').fetchall()
 rows=d.execute('select sum(rows) from source').fetchone()[0];assert rows==2802615 and d.execute('select count(*) from source').fetchone()[0]==12
 counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in ('observation','link')};assert counts=={'observation':105244,'link':134931}
 covered=d.execute('select count(*) from (select distinct anchor,native_id from link)').fetchone()[0];bylang=dict(d.execute('select language,sum(rows) from source group by language'));d.close()
 r={'schema':'stage61-glemm-join-replay/1','identity':json.loads(identity),'raw_rows':rows,'source_files':12,'rows_by_language':bylang,'counts':counts,'covered_candidate_occurrences':covered,'database_sha256':sha(partial),'database_bytes':partial.stat().st_size,'wall_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'confirmed_memberships':0}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(partial,target);os.replace(pending,report);print(canon(r),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:4]))
