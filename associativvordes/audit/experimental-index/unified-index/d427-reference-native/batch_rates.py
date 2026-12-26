"""Replay 30 immutable IPM sources once for the *full* R6 queue. Store spelling-only observations separately from POS/sense."""
import sqlite3,pathlib,json,hashlib,collections,sys,time,numbers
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
def run(db,old,new,*inputs):
 t=time.monotonic();db=pathlib.Path(db);old=pathlib.Path(old);new=pathlib.Path(new);d=sqlite3.connect(db);d.execute('pragma foreign_keys=on');d.execute('begin')
 d.execute('create table candidate_direct_form(donor_lang text,donor text,concept text,lang text,word text,v5_family text,role text,primary key(donor_lang,donor,concept,lang,word,v5_family,role)) without rowid')
 d.execute('create table candidate_rate(lang text,word text,source text,ipm real,primary key(lang,word,source)) without rowid')
 d.execute('create table candidate_rate_files(id text primary key,sha256 text,lookup_words integer,numeric_words integer)')
 wanted=collections.defaultdict(set);links=set()
 for path in inputs:
  for fam,dl,w,ci,target,ls,eq,dx in json.load(open(path)):
   for role,g in [('IDS_direct_form_not_yet_primary',eq),('morphological_base_not_yet_a_derivative_reading',dx)]:
    for l,words in g.items():
     for x in words:
      x=x[0] if isinstance(x,list) else x;links.add((dl,w,ci,l,x,fam,role));wanted[l].add(x)
 d.executemany('insert into candidate_direct_form values(?,?,?,?,?,?,?)',sorted(links))
 for id,l,f,sha in d.execute('select id,language,file,sha256 from source order by id').fetchall():
  p=new/f if (new/f).exists() else old/l/f
  assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==sha
  obs={}
  for v in values(p):
   assert isinstance(v,dict)
   for w,ipm in v.items():
    if w in wanted[l]:
     assert not isinstance(ipm,bool) and isinstance(ipm,(int,float)) and ipm>=0 and (w not in obs or obs[w]==ipm)
     obs[w]=ipm
  d.executemany('insert into candidate_rate values(?,?,?,?)',[(l,w,id,n) for w,n in sorted(obs.items())]);d.execute('insert into candidate_rate_files values(?,?,?,?)',(id,sha,len(wanted[l]),len(obs)))
 d.execute("""create view candidate_rate_profile as select l.lang,l.word,count(r.ipm) available_numeric,avg(r.ipm) mean_available_lemma_ipm,max(r.ipm) greatest_source_spelling_IPM, case when count(r.ipm)=0 then 'no_numerical_observation' else 'spelling_only_not_a_primary_verdict' end evidence from (select distinct lang,word from candidate_direct_form) l left join candidate_rate r using(lang,word) group by l.lang,l.word""")
 assert d.execute('select count(*) from candidate_rate_files').fetchone()==(30,)
 print('forms',sum(map(len,wanted.values())),'links',len(links),'observations',d.execute('select count(*) from candidate_rate').fetchone()[0],'direct',d.execute("select count(*) from (select distinct donor_lang,donor,concept,lang,word from candidate_direct_form where role like 'IDS%')").fetchone()[0], 'seconds',round(time.monotonic()-t,3))
 d.commit()
if __name__=='__main__':run(*sys.argv[1:])
