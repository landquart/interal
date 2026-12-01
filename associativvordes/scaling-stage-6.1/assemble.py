#!/usr/bin/env python3
"""Consolidate exact stage-6.1 source proposals, without promoting memberships."""
import argparse, hashlib, json, os, re, resource, sqlite3, time, zipfile
from pathlib import Path
D = {
 'native':('anchors.sqlite','f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104'),
 'graph':('graph.sqlite','5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629'),
 'glemm':('glemm-replay/glemm.sqlite','f7637892f4c778c63c067a1ee0f4fb1acee588b1716a4133d41d74d435d141af'),
 'wiki':('wiki-ru/wiktextract.sqlite','cc4f4370ecf384296c8af49800f184cba7fd0eb01eb601245847e3248894188b'),
 'search':('wiki-search/proposals.sqlite','4e2445f61aaebe55b6fac7f4e2a1cfe4e88d4be37d8afa4a88b1f606de8aca80')}
A={'de':(15479277879,'0d2d54f7183454ca15d070b436c998d66bb658728b5ba16c21db8fca8574af79'),
 'en':(15478272781,'29de5239eb34704a2293360b780bd4bf50d99d3a8291f8f96bf38921adfe10e1'),
 'es':(15479231929,'cf31c8fd28500ffc4a6e632871996817222b1dea0661ea11eaf3b843247e2655'),
 'fr':(15478532943,'2a9c1e9310bc1a95d4096eb9f680d459d62bde2bb84c05279169fc2f2ed71ffd'),
 'it':(15479096854,'daf691d15fc11a6026e60e28f057a8a8f32de9ba592b9fea11cd0f32703619a3'),
 'ru':(15477338731,'27dc173a1381d72139cc05a124035e7d321f81e918869b498fb7859fed95ede6'),
 'ru_projection':(15479775084,'a054a5a725111b0fb9d7f69e1966da68298a964c793c3e67adbca52248589b60')}
EXPECTED={'native_anchor':219619,'native_completed':2197,'native_candidate':9442,'native_evidence':15041,'graph_candidate':201656,'graph_evidence':41072,'glemm_observation':105244,'glemm_link':134931,'wiki_record':725193,'wiki_matched_raw':4571,'wiki_link':5239,'search_edge':77251,'search_proposal':125836,'frequency_source':23,'frequency_profile':9825,'frequency_observation':38742,'frequency_capture':2680490,'review_queue':9442}

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def scalar(d,q,args=()):return d.execute(q,args).fetchone()[0]
def mark(d,k):d.execute('insert into done values (?)',(k,))
def phase_done(d,k):return d.execute('select 1 from done where id=?',(k,)).fetchone() is not None

def copy(d,k,p):
 old=phase_done(d,k);d.execute('attach database ? as src',(f'file:{p}?mode=ro',))
 try:
  rows=d.execute("select name,sql from src.sqlite_master where type='table' order by name").fetchall()
  if k=='search':rows=[x for x in rows if x[0]!='diagnostic']
  rows.sort(key=lambda x:({'record':0,'observation':0,'matched_raw':1,'link':2}.get(x[0],0),x[0]))
  d.execute('begin immediate')
  with d:
   d.execute('pragma defer_foreign_keys=on')
   if not old:
    for t,ddl in rows:
     ddl=re.sub(r'(?i)\bcreate table\s+(?:if not exists\s+)?'+t+r'\b','CREATE TABLE '+k+'_'+t,ddl,count=1)
     ddl=re.sub(r'(?i)\breferences\s+([A-Za-z_][A-Za-z_0-9]*)',lambda m:'REFERENCES '+k+'_'+m.group(1),ddl);d.execute(ddl)
    for t,_ in rows:d.execute(f'insert into {k}_{t} select * from src.{t}')
    for i,t,ddl in d.execute("select name,tbl_name,sql from src.sqlite_master where type='index' and sql is not null order by name").fetchall():
     if t in dict(rows):d.execute(re.sub(r'(?i)\bindex\s+(?:if not exists\s+)?'+i+r'\s+on\s+'+t+r'\b',f'INDEX {k}_{i} ON {k}_{t}',ddl,count=1))
   for t,_ in rows:
    x,y=k+'_'+t,'src.'+t;check(scalar(d,'select count(*) from '+x)==scalar(d,'select count(*) from '+y),'count '+x)
    for a,b in ((x,y),(y,x)):check(d.execute(f'select 1 from (select * from {a} except select * from {b}) limit 1').fetchone() is None,'set mismatch '+x)
   if not old:mark(d,k)
 finally:d.execute('detach database src')

def freq(d,k,p):
 d.executescript('''CREATE TABLE IF NOT EXISTS frequency_source(id TEXT PRIMARY KEY,sha256 TEXT,records INTEGER);
 CREATE TABLE IF NOT EXISTS frequency_receipt(channel TEXT PRIMARY KEY,artifact INTEGER,payload BLOB);
 CREATE TABLE IF NOT EXISTS frequency_profile(channel TEXT,anchor TEXT,native_id TEXT,ordinal INTEGER,payload BLOB,PRIMARY KEY(channel,anchor,native_id),FOREIGN KEY(anchor,native_id) REFERENCES native_candidate(anchor,native_id)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS frequency_observation(channel TEXT,anchor TEXT,native_id TEXT,source_id TEXT,payload TEXT,PRIMARY KEY(channel,anchor,native_id,source_id),FOREIGN KEY(channel,anchor,native_id) REFERENCES frequency_profile(channel,anchor,native_id),FOREIGN KEY(source_id) REFERENCES frequency_source(id)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS frequency_capture(language TEXT,ordinal INTEGER,query TEXT,word TEXT,mask INTEGER,PRIMARY KEY(language,ordinal),UNIQUE(language,query,word)) WITHOUT ROWID;''')
 old=phase_done(d,'freq_'+k);l='ru' if k=='ru_projection' else k
 with zipfile.ZipFile(p) as z,d:
  rec=z.read('report.json' if k=='ru_projection' else l+'-receipt.json');r=json.loads(rec);n='ru-projected-frequency.jsonl' if k=='ru_projection' else l+'-native-frequency.jsonl';pin=r['sha256'] if k=='ru_projection' else r['nativeFrequencySHA256']
  sources=[(x['sourceId'] if k=='ru_projection' else x['id'],x['sha256'],x['records']) for x in r['receipts' if k=='ru_projection' else 'sourceReceipts']]
  if not old:d.execute('insert into frequency_receipt values (?,?,?)',(k,A[k][0],rec))
  else:check(d.execute('select artifact,payload from frequency_receipt where channel=?',(k,)).fetchone()==(A[k][0],rec),'receipt')
  for s in sources:
   if not old:d.execute('insert or ignore into frequency_source values (?,?,?)',s)
   check(d.execute('select id,sha256,records from frequency_source where id=?',(s[0],)).fetchone()==s,'source')
  h=hashlib.sha256();np=no=0
  with z.open(n) as f:
   for i,raw in enumerate(f,1):
    h.update(raw);v=json.loads(raw);key=(k,v['anchor'],v['native_id']);np+=1
    check(d.execute('select language,form,gloss,source_line from native_candidate where anchor=? and native_id=?',key[1:]).fetchone()==(l,v['form'],v['gloss'],v['source_line']),'candidate')
    check(v['membership']=='not_assessed' and v['A'] is None and v['P'] is None,'promotion')
    check({o['sourceId']:o['sourceSHA256'] for o in v['observations']}=={s[0]:s[1] for s in sources},'source scope')
    if not old:d.execute('insert into frequency_profile values (?,?,?,?,?)',(*key,i,raw))
    else:check(d.execute('select ordinal,payload from frequency_profile where channel=? and anchor=? and native_id=?',key).fetchone()==(i,raw),'profile')
    for o in v['observations']:
     row=(*key,o['sourceId'],canon(o));no+=1
     if not old:d.execute('insert into frequency_observation values (?,?,?,?,?)',row)
     else:check(scalar(d,'select payload from frequency_observation where channel=? and anchor=? and native_id=? and source_id=?',row[:4])==row[4],'observation')
  check(h.hexdigest()==pin,'profile hash')
  for t,count in [('frequency_profile',np),('frequency_observation',no)]:check(scalar(d,'select count(*) from '+t+' where channel=?',(k,))==count,'profile count')
  if k!='ru_projection':
   h=hashlib.sha256();b=[];counts={};cur=d.execute('select ordinal,query,word,mask from frequency_capture where language=? order by ordinal',(l,)) if old else None
   with z.open(l+'.jsonl') as f:
    for i,raw in enumerate(f,1):
     h.update(raw);q,w,m=json.loads(raw);counts[q]=counts.get(q,0)+1;check(q in r['counts'] and 1<=m<=7,'capture')
     if old:check(cur.fetchone()==(i,q,w,m),'capture changed')
     else:
      b.append((l,i,q,w,m))
      if len(b)==10000:d.executemany('insert into frequency_capture values (?,?,?,?,?)',b);b.clear()
    if old:check(cur.fetchone() is None,'extra capture')
    elif b:d.executemany('insert into frequency_capture values (?,?,?,?,?)',b)
   check(h.hexdigest()==r['sha256'] and all(counts.get(q,0)==v['union'] for q,v in r['counts'].items()),'capture hash')
  if not old:mark(d,'freq_'+k)

def queue(d):
 old=phase_done(d,'queue');d.execute('''CREATE TABLE IF NOT EXISTS review_queue(anchor TEXT,native_id TEXT,language TEXT,glemm_links INTEGER,wiki_links INTEGER,vasmer_links INTEGER,frequency_profiles INTEGER,normative_element_id TEXT,lexeme_id TEXT,sense_id TEXT,head_id TEXT,correspondence TEXT,semantics TEXT,membership TEXT,model_id TEXT,representative TEXT,A REAL,P REAL,PRIMARY KEY(anchor,native_id),FOREIGN KEY(anchor,native_id) REFERENCES native_candidate(anchor,native_id)) WITHOUT ROWID''')
 q='''WITH g AS (SELECT anchor,native_id,count(*) n FROM glemm_link GROUP BY anchor,native_id),w AS (SELECT anchor,native_id,count(*) n FROM wiki_link GROUP BY anchor,native_id),v AS (SELECT anchor,native_id,count(*) n FROM graph_vasmer_link GROUP BY anchor,native_id),f AS (SELECT anchor,native_id,count(*) n FROM frequency_profile GROUP BY anchor,native_id) SELECT c.anchor,c.native_id,c.language,coalesce(g.n,0),coalesce(w.n,0),coalesce(v.n,0),coalesce(f.n,0),NULL,NULL,NULL,NULL,NULL,NULL,'unassessed',NULL,NULL,NULL,NULL FROM native_candidate c LEFT JOIN g ON g.anchor=c.anchor AND g.native_id=c.native_id LEFT JOIN w ON w.anchor=c.anchor AND w.native_id=c.native_id LEFT JOIN v ON v.anchor=c.anchor AND v.native_id=c.native_id LEFT JOIN f ON f.anchor=c.anchor AND f.native_id=c.native_id'''
 with d:
  if not old:d.execute('insert into review_queue '+q);mark(d,'queue')
  for a,b in (('select * from review_queue',q),(q,'select * from review_queue')):check(d.execute(f'select 1 from (select * from ({a}) except select * from ({b})) limit 1').fetchone() is None,'queue')

def audit(d):
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(scalar(d,"select count(*) from sqlite_master where name like '%diagnostic%'")==0,'reference leaked')
 for t,n in EXPECTED.items():check(scalar(d,'select count(*) from '+t)==n,'count '+t)
 check(scalar(d,'select sum(records) from frequency_source')==8250110,'frequency rows')
 for t in ('glemm_link','wiki_link','graph_vasmer_link'):check(d.execute(f'select 1 from {t} x left join native_candidate c on c.anchor=x.anchor and c.native_id=x.native_id where c.native_id is null limit 1').fetchone() is None,'orphan '+t)
 check(scalar(d,"select count(*) from review_queue where frequency_profiles=0 or membership<>'unassessed' or normative_element_id is not null or lexeme_id is not null or sense_id is not null or head_id is not null or A is not null or P is not null")==0,'queue state')
 check(scalar(d,'select count(*) from done')==len(D)+len(A)+1,'phase count')
 return {'counts':EXPECTED,'with_source_proposal':scalar(d,'select count(*) from review_queue where glemm_links+wiki_links+vasmer_links>0'),'normative_denominator':None,'independent_quality':None,'confirmed_memberships':0}

def run(work,archives,out,stop=None):
 start=time.monotonic();out.mkdir(parents=True,exist_ok=True);paths={k:work/v[0] for k,v in D.items()};zips={k:archives/f'github-actions-artifact-{a}.zip' for k,(a,_) in A.items()}
 for k,p in paths.items():check(sha(p)==D[k][1],'database pin '+k)
 for k,p in zips.items():check(sha(p)==A[k][1],'artifact pin '+k)
 identity=canon({'schema':'stage61-source-store/1','databases':D,'artifacts':A,'code_sha256':sha(Path(__file__))});target=out/'source-store.sqlite';part=out/'source-store.partial.sqlite';report=out/'report.json';pending=out/'report.partial'
 if target.exists() or pending.exists():
  rp=report if report.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==json.loads(identity) and sha(db)==r['database_sha256'],'published checkpoint mismatch')
  with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as d:check(audit(d)==r['audit'] and scalar(d,'select identity from lock')==identity,'checkpoint audit')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,report)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}),flush=True);return
 d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL');d.executescript('CREATE TABLE IF NOT EXISTS lock(identity TEXT PRIMARY KEY);CREATE TABLE IF NOT EXISTS done(id TEXT PRIMARY KEY);')
 old=d.execute('select identity from lock').fetchone();check(old is None or old==(identity,),'checkpoint lock');d.execute('insert or ignore into lock values (?)',(identity,));d.commit();done=[x[0] for x in d.execute('select id from done order by id')];times={}
 for k in (*D,*('freq_'+k for k in A),'queue'):
  t=time.monotonic();copy(d,k,paths[k]) if k in D else freq(d,k[5:],zips[k[5:]]) if k.startswith('freq_') else queue(d);times[k]=time.monotonic()-t;print(canon({'phase':k,'replayed':k in done,'seconds':times[k]}),flush=True)
  if k==stop:d.close();raise SystemExit(75)
 result=audit(d);d.close();r={'identity':json.loads(identity),'audit':result,'phase_seconds':times,'revalidated_phases':done,'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_bytes':part.stat().st_size,'database_sha256':sha(part),'scientific_acceptance':False,'stage61_complete':False,'production_changed':False}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,report);print(canon(r),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('archives',type=Path);p.add_argument('out',type=Path);p.add_argument('--stop-after');a=p.parse_args();run(a.work,a.archives,a.out,a.stop_after)
