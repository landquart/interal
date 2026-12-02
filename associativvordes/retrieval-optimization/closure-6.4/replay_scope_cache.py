#!/usr/bin/env python3
"""Atomic, source-locked resumable replay of actual owner-scope route events.
The cache is derived from immutable witness logs; no membership inference.
"""
import collections, gzip, hashlib, json, os, pathlib as P, sqlite3, sys
CHANNEL={'formal':1,'native_graph':2,'dictionary_etymology':4,'dictionary_derived':8,'glemm':16,'owner_exact':32}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(b,m):
 if not b:raise ValueError(m)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def records(path):
 with gzip.open(path,'rt',encoding='utf-8') as f:
  for line,b in enumerate(f,1):yield line,json.loads(b)
def row(x):
 q,l,w,ch=x['query'],x['language'],x['word'],x['channel'];need(q.startswith('stage64:owner-family:') and l in ('en','de','fr','es','it','ru') and isinstance(w,str) and w and ch in CHANNEL and x['witness'],'event schema');return q,l,w,CHANNEL[ch]
def build(path,expected,target,interrupt_at=None,batch_size=4096):
 need(sha(path)==expected,'source witness pin');tmp=target.with_suffix('.partial');target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():
  with sqlite3.connect(target.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
   m=dict(db.execute('select key,value from meta'));need(m['source']==expected and m['state']=='complete','completed cache pin');need(db.execute('pragma integrity_check').fetchone()==('ok',),'cache integrity')
   # Verify contents against persisted digest, not only SQLite page consistency.
   need(m['logical_sha256']==logical(db),'completed cache content');return {'state':'already_complete','events':int(m['position']),'logical_sha256':m['logical_sha256']}
 db=sqlite3.connect(tmp);db.execute('pragma synchronous=FULL');db.executescript('''create table if not exists meta(key text primary key,value text);create table if not exists proposal(query text,language text,word text,mask integer check(mask>0),primary key(query,language,word)) without rowid;''');meta=dict(db.execute('select key,value from meta'));resumed=bool(meta)
 if resumed:
  need(meta['source']==expected,'checkpoint source pin');need(meta['state'] in ('partial','complete'),'checkpoint state');need(db.execute('pragma integrity_check').fetchone()==('ok',),'checkpoint integrity');need(meta['logical_sha256']==logical(db),'checkpoint content');pos=int(meta['position'])
 else:
  with db:db.executemany('insert into meta values (?,?)',[('source',expected),('position','0'),('state','partial'),('logical_sha256',logical(db))]);pos=0
 # Checkpoints track last committed line, and transactionally bind content digest.
 def commit(buf,position):
  with db:
   db.executemany('insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask',buf);db.execute("update meta set value=? where key='position'",(str(position),));db.execute("update meta set value=? where key='logical_sha256'",(logical(db),))
 buf=[];last=0
 for line,x in records(path):
  last=line
  if line<=pos:continue
  buf.append(row(x))
  if len(buf)>=batch_size or line==interrupt_at:
   commit(buf,line);buf.clear()
   if line==interrupt_at:db.close();return {'state':'interrupted','position':line,'resumed':resumed}
 if buf:commit(buf,last)
 need(last>=pos,'checkpoint beyond source');need(sha(path)==expected,'source changed during replay');h=logical(db);need(db.execute('pragma integrity_check').fetchone()==('ok',),'final cache integrity')
 with db:db.execute("update meta set value='complete' where key='state'");db.execute("update meta set value=? where key='logical_sha256'",(h,))
 count=db.execute('select count(*) from proposal').fetchone()[0];db.close();os.replace(tmp,target);return {'state':'complete','events':last,'pairs':count,'resumed':resumed,'logical_sha256':h}
def logical(db):
 h=hashlib.sha256()
 for r in db.execute('select query,language,word,mask from proposal order by query,language,word'):h.update((canon(r)+'\n').encode())
 return h.hexdigest()
if __name__=='__main__':print(canon(build(P.Path(sys.argv[1]),sys.argv[2],P.Path(sys.argv[3]))))
