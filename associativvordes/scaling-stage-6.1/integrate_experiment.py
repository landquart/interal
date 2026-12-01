#!/usr/bin/env python3
"""Atomic, source-locked stage 6.1 proposal index. No new normative claims."""
import argparse,hashlib,json,math,os,sqlite3,time,zipfile,resource
from pathlib import Path
PIN={'native':'f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104','cross':'1f94ca35ed23c164304298cd3f6a594d0d7869de9e97f21a12e7722db716628e','graph':'5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629'}
ART={'de':(15479277879,'0d2d54f7183454ca15d070b436c998d66bb658728b5ba16c21db8fca8574af79'),'es':(15479231929,'cf31c8fd28500ffc4a6e632871996817222b1dea0661ea11eaf3b843247e2655'),'it':(15479096854,'daf691d15fc11a6026e60e28f057a8a8f32de9ba592b9fea11cd0f32703619a3'),'fr':(15478532943,'2a9c1e9310bc1a95d4096eb9f680d459d62bde2bb84c05279169fc2f2ed71ffd'),'en':(15478272781,'29de5239eb34704a2293360b780bd4bf50d99d3a8291f8f96bf38921adfe10e1'),'ru':(15477338731,'27dc173a1381d72139cc05a124035e7d321f81e918869b498fb7859fed95ede6'),'ru_projection':(15479775084,'a054a5a725111b0fb9d7f69e1966da68298a964c793c3e67adbca52248589b60')}
WEIGHTS={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def verify_F(row):
 obs={o['sourceId']:o['ipm'] for o in row['observations']};cats=row['conditionalF']['categories'];used=[];s=[0.,0.];ipm=[0.,0.];total=sum(WEIGHTS[k] for k in cats)
 for cat,c in cats.items():
  ids=c['sourceIds'];used+=ids;assert ids
  w=WEIGHTS[cat]/total;assert math.isclose(c['weight'],w,abs_tol=1e-12)
  for i in (0,1):
   v=[obs[k][i] for k in ids];assert all(x is None or math.isfinite(x) and x>=0 for x in v)
   mean=None if any(x is None for x in v) else sum(v)/len(v);a=c['averageIpm'][i]
   assert (mean is None and a is None) or (mean is not None and a is not None and math.isclose(mean,a,rel_tol=1e-11,abs_tol=1e-12))
   f=100. if mean is None else min(100.,math.log1p(mean)/math.log(301)*100)
   assert math.isclose(f,c['F'][i],abs_tol=1e-9);s[i]+=w*f
   ipm[i]=None if ipm[i] is None or mean is None else ipm[i]+w*mean
 assert len(used)==len(obs)==len(set(used)) and set(used)==set(obs)
 assert all(math.isclose(min(100.,s[i]),row['conditionalF']['interval'][i],abs_tol=1e-9) for i in (0,1))
 for i in (0,1):
  a=row['conditionalF']['weightedIpm'][i];v=ipm[i];assert (a is None and v is None) or (a is not None and v is not None and math.isclose(a,v,rel_tol=1e-10,abs_tol=1e-12))
def audit(d):
 assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert not d.execute('PRAGMA foreign_key_check').fetchall()
 expected={'anchor':219619,'completed':2197,'candidate':9442,'evidence':15041,'glemm_observation':105244,'glemm_link':134931,'vasmer_article':63,'vasmer_link':66,'profile':9825,'pipeline_state':9442}
 for k,v in expected.items():assert d.execute('SELECT count(*) FROM '+k).fetchone()[0]==v,k
 assert d.execute("SELECT count(*) FROM pipeline_state WHERE membership!='unassessed' OR normative_element IS NOT NULL OR model_id IS NOT NULL").fetchone()[0]==0
 assert d.execute("SELECT count(*) FROM candidate c WHERE NOT EXISTS(SELECT 1 FROM profile p WHERE p.anchor=c.anchor AND p.native_id=c.native_id AND p.channel='exact')").fetchone()[0]==0
 assert d.execute("SELECT count(*) FROM candidate c WHERE c.language='ru' AND NOT EXISTS(SELECT 1 FROM profile p WHERE p.anchor=c.anchor AND p.native_id=c.native_id AND p.channel='ru_projection')").fetchone()[0]==0
 return {k:d.execute('SELECT count(*) FROM '+k).fetchone()[0] for k in list(expected)+['source_observation','source_catalog']}
def run(native,cross,graph,archives,out):
 start=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 for k,p in [('native',native),('cross',cross),('graph',graph)]:
  if sha(p)!=PIN[k]:raise ValueError('input pin '+k)
 paths={k:archives/f'github-actions-artifact-{a}.zip' for k,(a,_) in ART.items()}
 for k,p in paths.items():
  if sha(p)!=ART[k][1]:raise ValueError('artifact pin '+k)
 identity=canon({'source_databases':PIN,'frequency_artifacts':ART,'code_sha256':sha(Path(__file__))})
 target=out/'experiment.sqlite';report_path=out/'report.json';tmp=out/'experiment.partial.sqlite';rp=out/'report.partial'
 # A durable receipt is written before the DB rename. An interruption between
 # the two renames is recoverable without accepting any unverified bytes.
 if target.exists() or rp.exists():
  receipt=report_path if report_path.exists() else rp
  if not receipt.exists():raise ValueError('missing completion receipt')
  r=json.loads(receipt.read_text());dbpath=target if target.exists() else tmp
  if not dbpath.exists() or sha(dbpath)!=r['database_sha256']:raise ValueError('completed checkpoint modified')
  with sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True) as d:
   assert d.execute("SELECT v FROM meta WHERE k='input'").fetchone()[0]==identity;assert audit(d)==r['counts']
  if dbpath==tmp:os.replace(tmp,target)
  if receipt==rp:os.replace(rp,report_path)
  print(canon({'resumed':True,'seconds':time.monotonic()-start,'database_sha256':r['database_sha256']}));return r
 if tmp.exists():tmp.unlink() # only unpublished transaction, all pinned inputs remain intact
 d=sqlite3.connect(tmp);d.execute('PRAGMA foreign_keys=ON');d.execute('PRAGMA cache_size=-32768')
 for alias,p in [('n',native),('c',cross),('g',graph)]:d.execute('ATTACH DATABASE ? AS '+alias,(f'file:{p}?mode=ro',));assert d.execute('PRAGMA '+alias+'.quick_check').fetchone()[0]=='ok'
 d.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
 CREATE TABLE anchor(id TEXT PRIMARY KEY,language TEXT,form TEXT,gloss TEXT,priority TEXT,selected INTEGER);
 CREATE TABLE completed(anchor TEXT PRIMARY KEY REFERENCES anchor(id));
 CREATE TABLE candidate(anchor TEXT REFERENCES completed(anchor),native_id TEXT,language TEXT,form TEXT,gloss TEXT,source_line INTEGER,PRIMARY KEY(anchor,native_id)) WITHOUT ROWID;
 CREATE TABLE evidence(anchor TEXT REFERENCES completed(anchor),line INTEGER,parent TEXT,child TEXT,kind TEXT,raw_parent TEXT,PRIMARY KEY(anchor,line,parent)) WITHOUT ROWID;
 CREATE TABLE glemm_observation(source_id TEXT,line INTEGER,language TEXT,lemma1 TEXT,cat1 TEXT,lemma2 TEXT,cat2 TEXT,raw BLOB,PRIMARY KEY(source_id,line)) WITHOUT ROWID;
 CREATE TABLE glemm_link(anchor TEXT,native_id TEXT,source_id TEXT,line INTEGER,endpoint INTEGER,channel TEXT,PRIMARY KEY(anchor,native_id,source_id,line,endpoint,channel),FOREIGN KEY(anchor,native_id) REFERENCES candidate(anchor,native_id),FOREIGN KEY(source_id,line) REFERENCES glemm_observation(source_id,line)) WITHOUT ROWID;
 CREATE TABLE vasmer_article(number INTEGER PRIMARY KEY,line_end INTEGER,word TEXT,payload TEXT);
 CREATE TABLE vasmer_link(anchor TEXT,native_id TEXT,article INTEGER REFERENCES vasmer_article(number),channel TEXT,PRIMARY KEY(anchor,native_id,article,channel),FOREIGN KEY(anchor,native_id) REFERENCES candidate(anchor,native_id)) WITHOUT ROWID;
 CREATE TABLE profile(anchor TEXT,native_id TEXT,channel TEXT,payload TEXT,PRIMARY KEY(anchor,native_id,channel),FOREIGN KEY(anchor,native_id) REFERENCES candidate(anchor,native_id)) WITHOUT ROWID;
 CREATE TABLE source_catalog(id TEXT PRIMARY KEY,sha256 TEXT,records INTEGER);
 CREATE TABLE source_observation(anchor TEXT,native_id TEXT,channel TEXT,source_id TEXT REFERENCES source_catalog(id),payload TEXT,PRIMARY KEY(anchor,native_id,channel,source_id),FOREIGN KEY(anchor,native_id,channel) REFERENCES profile(anchor,native_id,channel)) WITHOUT ROWID;
 CREATE TABLE pipeline_state(anchor TEXT,native_id TEXT,normative_element TEXT,identity_status TEXT,correspondence TEXT,semantics TEXT,membership TEXT,lexical_frequency TEXT,model_id TEXT,representative TEXT,association TEXT,PRIMARY KEY(anchor,native_id),FOREIGN KEY(anchor,native_id) REFERENCES candidate(anchor,native_id)) WITHOUT ROWID;''')
 with d:
  d.execute('INSERT INTO meta VALUES (?,?)',('input',identity))
  for name,query in [('anchor','n.anchor'),('completed','n.completed'),('candidate','n.candidate'),('evidence','n.evidence'),('glemm_observation','c.glemm_observation'),('glemm_link','c.link'),('vasmer_article','g.vasmer_article'),('vasmer_link','g.vasmer_link')]:d.execute('INSERT INTO '+name+' SELECT * FROM '+query)
  # Both independent copies of native rows must agree, not just counts.
  for left,right in [('n.candidate','c.candidate'),('n.evidence','c.etymdb_evidence')]:
   for a,b in [(left,right),(right,left)]:assert d.execute(f'SELECT count(*) FROM (SELECT * FROM {a} EXCEPT SELECT * FROM {b})').fetchone()[0]==0
  bykey={(a,i):(l,w,g,n) for a,i,l,w,g,n in d.execute('SELECT * FROM candidate')};catalog={};fcounts={};verified=0
  for k,path in sorted(paths.items()):
   channel='ru_projection' if k=='ru_projection' else 'exact';lang='ru' if k=='ru_projection' else k
   with zipfile.ZipFile(path) as z:
    if channel=='exact':
     receipt=json.loads(z.read(lang+'-receipt.json'));name=lang+'-native-frequency.jsonl';pin=receipt['nativeFrequencySHA256'];sources=[(r['id'],r['sha256'],r['records']) for r in receipt['sourceReceipts']];assert all(r['availability']=='verified' for r in receipt['sourceReceipts'])
    else:
     receipt=json.loads(z.read('report.json'));name='ru-projected-frequency.jsonl';pin=receipt['sha256'];sources=[(r['sourceId'],r['sha256'],r['records']) for r in receipt['receipts']]
    raw=z.read(name);assert hashlib.sha256(raw).hexdigest()==pin
    for sid,s,records in sources:
     if sid in catalog:assert catalog[sid]==(s,records)
     else:catalog[sid]=(s,records);d.execute('INSERT INTO source_catalog VALUES (?,?,?)',(sid,s,records))
    count=0;positive=0
    for line in raw.splitlines():
     r=json.loads(line);a,i=r['anchor'],r['native_id'];assert r['language']==lang and bykey[a,i]==(lang,r['form'],r['gloss'],r['source_line']);assert r['membership']=='not_assessed' and r['A'] is None and r['P'] is None
     verify_F(r);verified+=1;assert set(x['sourceId'] for x in r['observations'])=={x[0] for x in sources};count+=1
     d.execute('INSERT INTO profile VALUES (?,?,?,?)',(a,i,channel,canon(r)))
     found=False
     for obs in r['observations']:
      sid=obs['sourceId'];assert catalog[sid][0]==obs['sourceSHA256'];lo,hi=obs['ipm'];assert lo==0 and (hi is None or hi>=0)
      for rr in obs['rows']:assert math.isfinite(rr['ipm']) and rr['ipm']>=0
      if obs['rows']:found=True
      d.execute('INSERT INTO source_observation VALUES (?,?,?,?,?)',(a,i,channel,sid,canon(obs)))
     positive+=found
    fcounts[k]={'profiles':count,'with_spelling_rows':positive}
  assert len(catalog)==23 and sum(r[1] for r in catalog.values())==8250110
  d.execute("INSERT INTO pipeline_state SELECT anchor,native_id,NULL,'source_native_unaligned','unassessed','unassessed','unassessed','identity_and_sense_unresolved',NULL,NULL,'unassessed' FROM candidate")
  counts=audit(d)
  anchors=[r[0] for r in d.execute('SELECT id FROM anchor ORDER BY priority,id')];actual={r[0] for r in d.execute('SELECT anchor FROM completed')};assert set(anchors[:2197])==actual
  prefixes={str(p):{'units':(len(anchors)*p+99)//100,'sha256':hashlib.sha256('\n'.join(anchors[:(len(anchors)*p+99)//100]).encode()).hexdigest()} for p in (1,5,25,100)};assert prefixes['1']['sha256']=='2a237ef5206e90e96e0b8be6124261a6c7db4914a90fd8d5c1b27c5f9965e6c0'
  unique=d.execute('SELECT count(DISTINCT native_id) FROM candidate').fetchone()[0];bylang=dict(d.execute('SELECT language,count(*) FROM candidate GROUP BY language'));glosses=d.execute("SELECT count(*) FROM candidate WHERE length(trim(gloss))>0").fetchone()[0]
 d.close()
 report={'schema':'stage61-integrated-proposal-index/1','scope':'one percent of pinned EtymDB native-anchor proposal universe, not full Interal normative scope','counts':counts,'candidate_languages':bylang,'distinct_native_candidate_ids':unique,'nonempty_gloss_occurrences':glosses,'frequency_profiles':fcounts,'arithmetic_rechecked':verified,'prefixes':prefixes,'normative_denominator':None,'confirmed_memberships':0,'scientific_acceptance':False,'input_identity':json.loads(identity),'database_sha256':sha(tmp),'database_bytes':tmp.stat().st_size,'seconds':time.monotonic()-start,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 with rp.open('w') as f:f.write(canon(report)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,target);os.replace(rp,report_path);print(canon(report));return report
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('native','cross','graph','archives','out')];a=p.parse_args();run(a.native,a.cross,a.graph,a.archives,a.out)
