#!/usr/bin/env python3
"""Offline stage 4.2 GLeMM source observation index. No reviewed identity or membership writes."""
import argparse, base64, bz2, hashlib, json, sqlite3, time, unicodedata as ud, zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote
import platform

REV='395020177a96a81177582fb59664509ff015f934'
VERSION='isolated-morphology-import/1.0.2'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
POS={'N':'NOUN','V':'VERB','A':'ADJ','J':'ADJ','R':'ADV','D':'ADV'}
UPOS=set('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split())
LOCK={
'deu':[('defs','c22cb69cfdf677d78e25d806079f0768b65382e5d34ce9cce26e41811fc92f54',1636674,42438),('pairs','2463ba12123fabb48542327ea241ca4bdb26a5acb1d6c864cac4e828eb7d8d40',1067083,136248)],
'eng':[('defs','8dc73d48dfe8f687c3686230371d0e3218719852f9e3f924cbe9bb6f8ba6a09e',7094764,271496),('pairs','67073ab267768413b9e407080743d4e4e2aa36fed932600fc18fcd80f35b15db',5578736,779170)],
'esp':[('defs','388e44640608d0b7ca31bf08f6f1ec30fa5517864182e75efabdeabfc5d18266',666727,19548),('pairs','033a3e8679e49d0788f39c10e7e1bc641250290a6fbae8877df0653f10b81754',537465,70531)],
'fra':[('defs','d18c771f78332d03c8e2717a7a140ed541462f57de3d1262e616e7c69d00a6b4',2653817,86526),('pairs','d88e7d532994f6b03f09e6dc2913c7a2ae92b91749e476c54b75074a69dfc8b2',1960093,271343)],
'ita':[('defs','be2fac7b7be3147ce004be6cf5f8a26524983c6744e669f293b36f6007e85491',315630,9569),('pairs','d536c3d310f95d367ac7446f5e7fb6a16c9e49c5d14f95bbc4094cdc8abf38cc',903092,121400)],
'rus':[('defs','45faa636451ec9021e96e3c281aafdb24eb0e03cf4d7051fbe69dc9b04da58e4',5082025,261713),('pairs','ceb1e57f137c808ba677dbe70115b36570a15109e8ba8e19b2b6e7a034f69f92',4796104,732633)]}
REQ=['lemma1','cat1','lemma2','cat2','stem','exponent1','exponent2']
PUNCT=str.maketrans({'’':"'",'‘':"'",'ʼ':"'",'‐':'-','‑':'-','‒':'-','–':'-'})
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def nfc(x):return ud.normalize('NFC',x)
def stage_id(kind,*parts):return 'stage42:'+kind+':'+quote(stable(parts),safe="~!*'()-._")
def keys(lang,word):
 c=nfc(word);e=c.lower();p=e.translate(PUNCT);l=nfc(''.join(x for x in ud.normalize('NFD',p) if not ud.category(x).startswith('M')))
 return list(dict.fromkeys([c,e,p,l]+([p.replace('ß','ss')] if lang=='de' else [])+([p.replace('ё','е')] if lang=='ru' else [])))
def fields(data):return data.decode('utf-8','strict').rstrip('\n').removesuffix('\r').split('\t')
def lexeme(lang,rh,role,original,tag):
 if not original.strip():raise ValueError('empty lemma')
 native=[rh,role]
 return {'id':'lexeme:'+digest(['GLeMM','2.0',REV,lang,native]),'native_key':native,'lemma':nfc(original),'original':original,'native_pos':tag,'pos':POS.get(tag,tag if tag in UPOS else None),'language':lang,'lookup':nfc(original).casefold(),'identity_resolution':'unresolved','sense_scope':'unresolved'}
def record(lang,artifact,sha,physical,header,data):
 fs=fields(data)
 if len(fs)!=len(header) or not data.strip():raise ValueError('invalid row '+artifact+':'+str(physical))
 raw=dict(zip(header,fs));rh=hashlib.sha256(data).hexdigest();eid='evidence:'+digest([artifact,REV,sha,None,physical,rh,VERSION]);ls=[lexeme(lang,rh,role,raw['lemma'+str(i)],raw['cat'+str(i)]) for i,role in [(1,'left'),(2,'right')]]
 claim={'type':'morphological_relatedness','direction':'unknown','participants':[l['id'] for l in ls],'parameters':{k:raw[k] for k in ['stem','exponent1','exponent2']},'lineage':{'upstream':'MorphyNet','status':'possible_dataset_dependency','exact_row':None}}
 return {'schema_version':'morphology-import-record/1','id':eid,'body':{'source':'GLeMM','resource':'2.0','revision':REV,'artifact':artifact,'language':lang,'raw_locator':{'line':physical,'raw_sha256':rh,'artifact_sha256':sha,'member':None},'raw_fields':raw,'original_line_base64':base64.b64encode(data).decode('ascii'),'normalized':{'lexemes':ls,'claims':[claim],'definitions':{k:raw[k] for k in ['definition2','lemmatized_definition2'] if k in raw}},'review_status':'unreviewed','establishes_membership':False}}
def verify(archive):
 with zipfile.ZipFile(archive) as z:
  names=z.namelist();assert len(names)==len(set(names));manifest=json.loads(z.read('source-lock.json'));a={x['path']:x for x in manifest['artifacts']};expected={f'GLeMM/{l}/{k}.tsv.bz2' for l,ps in LOCK.items() for k,*_ in ps}
  if set(a)!=expected or not {'GLeMM-LICENSE.txt','GLeMM-Readme.md','GLeMM-output-Readme.md'}<=set(names):raise ValueError('archive inventory')
  for l,ps in LOCK.items():
   for k,h,n,c in ps:
    path=f'GLeMM/{l}/{k}.tsv.bz2';x=a[path];wanted=(f'GLeMM:{l}:{k}.tsv.bz2','GLeMM','2.0',REV,l,'glemm_'+k,h,n,'CC-BY-4.0');actual=tuple(x[t] for t in ['id','source','resource','revision','language','format','sha256','bytes','license'])
    if actual!=wanted:raise ValueError('source-lock mismatch '+path)
    with z.open(path) as f:
     hh=hashlib.sha256();nn=0
     for b in iter(lambda:f.read(1048576),b''):hh.update(b);nn+=len(b)
    if (hh.hexdigest(),nn)!=(h,n):raise ValueError('source byte mismatch '+path)
 with open(archive,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def partition(archive,output,l3):
 lang=LANG[l3];out=Path(output)/('glemm-'+l3+'.sqlite');tmp=out.with_suffix('.partial');start=time.monotonic();db=sqlite3.connect(tmp);logical=hashlib.sha256();report={'partition':'glemm-'+l3+'-v1.0.2','language':lang,'artifacts':[],'records':0,'lexicalObservations':0,'claims':0,'inflections':0,'productionChanged':False,'independentTest':False,'runtime':{'python':platform.python_version(),'unicode':ud.unidata_version,'sqlite':sqlite3.sqlite_version}}
 try:
  db.executescript('PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;PRAGMA cache_size=-32768;PRAGMA temp_store=FILE;CREATE TABLE artifacts(artifact INTEGER PRIMARY KEY,id TEXT UNIQUE,sha TEXT,header TEXT);CREATE TABLE records(rid INTEGER PRIMARY KEY,artifact INTEGER,physical INTEGER,evidence_id TEXT,raw BLOB);CREATE TABLE observations(oid INTEGER PRIMARY KEY,rid INTEGER,role INTEGER,existing_lexeme_id TEXT,observation_id TEXT,canonical TEXT);CREATE TABLE lookup(key TEXT,oid INTEGER);CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);')
  with zipfile.ZipFile(archive) as z:
   for ai,(k,sha,size,expected) in enumerate(LOCK[l3],1):
    artifact=f'GLeMM:{l3}:{k}.tsv.bz2';count=0
    with z.open(f'GLeMM/{l3}/{k}.tsv.bz2') as compressed,bz2.BZ2File(compressed) as f:
     header=fields(f.readline());required=REQ+(['definition2','lemmatized_definition2'] if k=='defs' else [])
     if len(header)!=len(set(header)) or not set(required)<=set(header):raise ValueError('invalid header '+artifact)
     db.execute('INSERT INTO artifacts VALUES(?,?,?,?)',(ai,artifact,sha,stable(header)))
     rr=[];oo=[];kk=[]
     def flush():
      db.executemany('INSERT INTO records VALUES(?,?,?,?,?)',rr);db.executemany('INSERT INTO observations VALUES(?,?,?,?,?,?)',oo);db.executemany('INSERT INTO lookup VALUES(?,?)',kk);rr.clear();oo.clear();kk.clear();db.commit()
     for line,data in enumerate(f,2):
      r=record(lang,artifact,sha,line,header,data);eid=r['id'];rid=report['records']+count+1;rr.append((rid,ai,line,eid,data))
      for i,x in enumerate(r['body']['normalized']['lexemes']):
       oid=2*rid+i;sid=stage_id('observation','GLeMM','2.0',REV,lang,eid,str(i));oo.append((oid,rid,i,x['id'],sid,x['lemma']));kk.extend((key,oid) for key in keys(lang,x['lemma']));logical.update((stable([sid,x['id'],x['lemma'],x['native_key'],[]])+'\n').encode())
      count+=1
      if len(rr)>=5000:flush()
     if rr:flush()
    if count!=expected:raise ValueError('published count mismatch '+artifact)
    report['artifacts'].append({'artifact':artifact,'sha256':sha,'bytes':size,'records':count,'expected':expected,'status':'verified'});report['records']+=count;report['claims']+=count;report['lexicalObservations']+=2*count;print(artifact,count,flush=True)
  db.executescript('CREATE UNIQUE INDEX record_loc ON records(artifact,physical);CREATE UNIQUE INDEX record_evidence ON records(evidence_id);CREATE UNIQUE INDEX observation_identity ON observations(observation_id);CREATE INDEX observation_record ON observations(rid);CREATE INDEX observation_native ON observations(existing_lexeme_id);CREATE UNIQUE INDEX lookup_key ON lookup(key,oid);')
  report['existingLexemeIds']=db.execute('SELECT count(DISTINCT existing_lexeme_id) FROM observations').fetchone()[0];report['lookupRows']=db.execute('SELECT count(*) FROM lookup').fetchone()[0];report['logicalProjectionSHA256']=logical.hexdigest()
  if db.execute('PRAGMA quick_check').fetchone()[0]!='ok' or db.execute('SELECT count(*) FROM records').fetchone()[0]!=report['records'] or db.execute('SELECT count(*) FROM observations').fetchone()[0]!=report['lexicalObservations']:raise ValueError('index integrity')
  report.update(status='PASS',elapsedSeconds=round(time.monotonic()-start,3));db.execute('INSERT INTO metadata VALUES(?,?)',('receipt',stable(report)));db.commit();db.close();tmp.rename(out);(Path(output)/('glemm-'+l3+'-receipt.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');return report
 except BaseException:
  db.close();tmp.unlink(missing_ok=True);raise

def lookup(db_path,word):
 db=sqlite3.connect('file:'+str(Path(db_path).resolve())+'?mode=ro',uri=True);receipt=json.loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0]);lang=receipt['language'];rows={}
 try:
  for k in keys(lang,word):
   for rid,artifact,sha,line,header,raw,eid in db.execute('SELECT DISTINCT r.rid,a.id,a.sha,r.physical,a.header,r.raw,r.evidence_id FROM lookup l JOIN observations o ON o.oid=l.oid JOIN records r ON r.rid=o.rid JOIN artifacts a ON a.artifact=r.artifact WHERE l.key=?',(k,)):
    r=record(lang,artifact,sha,line,json.loads(header),raw)
    if r['id']!=eid:raise ValueError('stored record mismatch')
    rows[rid]=r
  return [rows[k] for k in sorted(rows)]
 finally:db.close()
def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True);b=sub.add_parser('build');b.add_argument('--archive',required=True,type=Path);b.add_argument('--output',required=True,type=Path);b.add_argument('--workers',type=int,default=3);q=sub.add_parser('lookup');q.add_argument('--db',required=True,type=Path);q.add_argument('--word',required=True);a=p.parse_args()
 if a.action=='lookup':
  for r in lookup(a.db,a.word):print(stable(r))
  return
 root=a.output.resolve();repo=Path(__file__).resolve().parents[2]
 if (repo/'.git').exists() and root.is_relative_to(repo):raise ValueError('output inside checkout')
 root.mkdir(parents=True,exist_ok=False);ah=verify(a.archive);reports={}
 with ProcessPoolExecutor(max_workers=a.workers) as pool:
  tasks={pool.submit(partition,a.archive,root,l):l for l in LOCK}
  for f in as_completed(tasks):
   l=tasks[f];reports[l]=f.result();print('PASS',l,reports[l]['records'],flush=True)
 summary={'version':'stage42-glemm-offline/1','sourceLockGitBlob':'1686e39064507876468f88112b89a7c3786bb22f','sourceRevision':REV,'archiveSHA256':ah,'codeSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'verifiedArtifacts':12,'partitions':reports,'records':sum(r['records'] for r in reports.values()),'lexicalObservations':sum(r['lexicalObservations'] for r in reports.values()),'productionChanged':False,'independentTest':False,'status':'PASS'};(root/'SUMMARY.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,sort_keys=True)+'\n');print(stable(summary))
if __name__=='__main__':main()
