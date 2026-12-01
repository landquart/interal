"""Audit the entire recovered stage-5.2 carrier space and publish a lossless delta.
No raw source or archive scope table is overwritten. New origin paths reference
the exact 5.4 discovery artifacts. No spelling is a lexical identity.
"""
import json,sys,pathlib,sqlite3,hashlib,zipfile,tempfile,shutil,collections,unicodedata,os
PIN='74377b278868f45d1bc0e3097bf4a7c29e2fd33660e8f33878f1d65bd14b93f3'
archive,root,out=map(pathlib.Path,sys.argv[1:4])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
assert sha(archive)==PIN
idx=json.loads((root/'index.json').read_text());d=json.loads((root/'discovery.json').read_text())
report=json.loads((root/'report.json').read_text());byScope={}
for bucket in ('working','frequencyPending','deferred','excluded'):
 for r in idx[bucket]:
  assert r['id'] not in byScope
  byScope[r['id']]=(bucket,r)
def key(e,l,w):return (e,l,unicodedata.normalize('NFC',w))
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as t,zipfile.ZipFile(archive) as z:
 prior=json.loads(z.read('inventory.json'))
 p=pathlib.Path(t)/'inventory.sqlite'
 with z.open('inventory.sqlite') as f,p.open('wb') as w:shutil.copyfileobj(f,w)
 db=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)
 assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
 n=db.execute('SELECT count(*) FROM bucket').fetchone()[0];assert n==prior['buckets']==1440021
 origins=db.execute('SELECT count(*) FROM origin').fetchone()[0]
 old=dict(db.execute('SELECT id,bucket FROM scope'))
 assert set(old)==set(byScope) and len(old)==151
 assert {i for i,b in old.items() if b=='working'}=={i for i,(b,r) in byScope.items() if b=='working'}
 newfile=out/'delta.sqlite'
 tmp=out/'delta.partial'
 if tmp.exists():tmp.unlink()
 delta=sqlite3.connect(tmp)
 delta.executescript('''CREATE TABLE candidate(element TEXT,language TEXT,lemma TEXT,prior_present INTEGER,PRIMARY KEY(element,language,lemma)) WITHOUT ROWID;
 CREATE TABLE origin(element TEXT,language TEXT,lemma TEXT,artifact TEXT,locator TEXT,PRIMARY KEY(element,language,lemma,artifact,locator)) WITHOUT ROWID;
 CREATE TABLE scope(id TEXT PRIMARY KEY,element TEXT,language TEXT,lemma TEXT,bucket TEXT,prior_bucket TEXT,payload TEXT);
 CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);''')
 for i,(b,r) in sorted(byScope.items()):
  s=r['scope'];delta.execute('INSERT INTO scope VALUES(?,?,?,?,?,?,?)',(i,*key(s['elementId'],s['language'],s['lemma']),b,old[i],canon(r)))
 lookup='SELECT 1 FROM bucket WHERE element=? AND language=? AND lemma=?'
 def put(k,artifact,locator):
  present=db.execute(lookup,k).fetchone() is not None
  delta.execute('INSERT OR IGNORE INTO candidate VALUES(?,?,?,?)',(*k,int(present)))
  delta.execute('INSERT OR IGNORE INTO origin VALUES(?,?,?,?,?)',(*k,artifact,locator))
 for f in d['families']:
  paths={p['id'] for p in f['paths']}
  for c in f['candidates']:
   k=key(f['elementId'],c['language'],c['lemma'])
   assert all(x in paths for x in c['paths'])
   for path in c['paths']:put(k,'discovery.json',canon([f['elementId'],c['id'],path]))
 morph=root/'morph-expansion.json'
 if morph.exists():
  m=json.loads(morph.read_text())
  for i,r in enumerate(m['paths']):
   target=r['target'];assert r['establishesMembership'] is False
   put(key(target['elementId'],target['language'],target['lemma']),'morph-expansion.json',str(i))
 new=delta.execute('SELECT count(*) FROM candidate WHERE prior_present=0').fetchone()[0]
 before_lang=dict(db.execute('SELECT language,count(*) FROM bucket GROUP BY language'))
 after_lang={l:before_lang.get(l,0)+delta.execute('SELECT count(*) FROM candidate WHERE language=? AND prior_present=0',(l,)).fetchone()[0] for l in ('en','de','fr','es','it','ru')}
 delta.execute('INSERT INTO metadata VALUES(?,?)',('source',canon({'artifact':15426496011,'sha256':PIN,'member':'inventory.sqlite','baseBuckets':n,'indexFingerprint':idx['fingerprint']})))
 delta.commit();assert delta.execute('PRAGMA quick_check').fetchone()[0]=='ok'
 npaths=delta.execute('SELECT count(*) FROM origin').fetchone()[0]
 delta.close();os.replace(tmp,newfile)
 changes=[{'scope':i,'before':old[i],'after':b} for i,(b,r) in byScope.items() if old[i]!=b]
 result={'schema':'stage54-inventory-overlay/1','baseArtifact':15426496011,'baseSHA256':PIN,'priorBuckets':n,'priorOrigins':origins,'additionalBuckets':new,
  'unionBuckets':n+new,'byLanguage':after_lang,'newOriginLocators':npaths,'allPriorBucketsPreserved':True,'allPriorOriginLocatorsPreserved':True,
  'scopedDecisions':len(byScope),'workingPreserved':len(idx['working']),'statusTransitions':changes,'newDeltaSHA256':sha(newfile),'deltaBytes':newfile.stat().st_size,
  'indexSHA256':sha(root/'index.json'),'discoverySHA256':sha(root/'discovery.json'),'morphologySupplementUsed':morph.exists(),'openVocabularyExhausted':False,
  'independentTestUsed':False,'productionChanged':False}
 db.close()
(out/'inventory-audit.json').write_text(canon(result)+'\n');print(canon({k:v for k,v in result.items() if k!='statusTransitions'}))
