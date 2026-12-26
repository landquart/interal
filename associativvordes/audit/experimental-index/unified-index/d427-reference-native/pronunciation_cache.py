from pathlib import Path
import sqlite3,hashlib,json,sys,time,collections
def values(p):
 dec=json.JSONDecoder()
 with open(p,encoding='utf8') as f:
  buf='';eof=False
  def read():
   nonlocal buf,eof
   x=f.read(65536);buf+=x;eof=not x
  def strip():
   nonlocal buf
   buf=buf.lstrip()
   while not buf and not eof:read();buf=buf.lstrip()
  def literal(v):
   nonlocal buf
   strip();assert buf.startswith(v);buf=buf[len(v):]
  def obj():
   nonlocal buf
   strip()
   while True:
    try:x,i=dec.raw_decode(buf);buf=buf[i:];return x
    except json.JSONDecodeError:
     if eof:raise
     read()
  literal('{');strip()
  while not buf.startswith('}'):
   key=obj();assert isinstance(key,str);literal(':');yield obj();strip()
   if buf.startswith('}'):break
   literal(',')
  literal('}');strip();assert not buf

def apply(db,ipa,old,new):
 d=sqlite3.connect(Path(db).resolve().as_uri(),uri=True);d.execute('pragma foreign_keys=on');d.execute('attach ? as ip',(Path(ipa).resolve().as_uri()+'?mode=ro&immutable=1',));d.execute('begin')
 d.execute('create table pronunciation_observation as select * from ip.ipa_article');d.execute('create unique index ipa_address on pronunciation_observation(lang,line,idx)');d.execute('create index ipa_word on pronunciation_observation(lang,word,pos)');d.execute('create table pronunciation_manifest as select * from ip.ipa_scan')
 d.execute('create table indexed_lemma_rate(lang text,word text,source text,ipm real,primary key(lang,word,source)) without rowid')
 d.execute('insert into indexed_lemma_rate select * from candidate_rate')
 needed=collections.defaultdict(set)
 for l,w in d.execute('select language,word from catalogue union select language,word from family_primary_candidates'):needed[l].add(w)
 N=0;start=time.monotonic()
 for id,l,f,sha in d.execute('select id,language,file,sha256 from source order by id').fetchall():
  p=Path(new)/f if (Path(new)/f).exists() else Path(old)/l/f;assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==sha
  todo=needed[l]-{w for w, in d.execute('select word from candidate_rate where lang=? and source=?',(l,id))}
  for v in values(p):
   for w,n in v.items():
    if w in todo:d.execute('insert or ignore into indexed_lemma_rate values(?,?,?,?)',(l,w,id,n));N+=1
 d.execute('create view lemma_mean_observed_ipm as select lang,word,count(*) n,avg(ipm) ipm from indexed_lemma_rate group by lang,word')
 d.commit();print('extra',N,'seconds',round(time.monotonic()-start,2))
if __name__=='__main__':apply(*sys.argv[1:])
