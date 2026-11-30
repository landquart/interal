"""Attach the archived 4.5 source inventory to the frozen 4.9 decision layer.

The SQLite index contains retrieval buckets and immutable archive locators.
A bucket is not a lexeme, head, sense, correspondence or membership.
Only 4.9 exact scoped decisions retain their existing status.
"""
import argparse, collections, gzip, hashlib, json, os, pathlib, sqlite3, tempfile, time, unicodedata, zipfile

PINS={
 '15407835547':'7d26fb79fea6f8905eca398e83a58db238ea9de582d3d20ef2744a4594af2f01',
 '15406214989':'cbc887b2ba97ce2fad3b6f860b329ef169f732c795b69b526450bd3c43160afe',
 '15407347820':'59d920935c07a26a2a3f2e69af199c6e75ce8c8bc14cf7eb6be8b6b0b7b8b7a7',
 '15422104222':'bacdae968246561fa0350130a17bebf94fe98fe2bbabfb652cccf8d43eae506b'}
BASE='22a6e8ca0d683486a5e3667dc13ed87b9721e37c'
LANGS=('en','de','fr','es','it','ru')
PARTS=('integrated49','corpus45','morph_formal45','morph_branch45','context45')
BUCKETS=('working','frequencyPending','deferred','excluded')
def sha(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def nfc(x):return unicodedata.normalize('NFC',x)
def key(e,l,w):
 assert l in LANGS and isinstance(w,str) and w.strip()
 return (e,l,nfc(w))
def output(path,data):
 b=(canon(data)+'\n').encode()
 if path.exists():
  if path.read_bytes()!=b:raise ValueError('immutable report differs')
  return
 with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
  t.write(b);t.flush();os.fsync(t.fileno())
 try:os.link(t.name,path)
 finally:os.unlink(t.name)
def archives(directory):
 result={}
 for id,h in PINS.items():
  p=directory/('github-actions-artifact-'+id+'.zip')
  if not p.exists():p=directory/(id+'.zip')
  if sha(p)!=h:raise ValueError('archive hash mismatch '+id)
  result[id]=zipfile.ZipFile(p)
 return result
def load(z,n):return json.loads(z.read(n))
def cold(z,name):
 rows=[n for n in z.namelist() if '/cold-a/' in n and n.endswith('/'+name+'.json')]
 assert len(rows)==1
 return rows[0],load(z,rows[0])
def analyze(directory,dbpath,reportpath):
 start=time.monotonic();z=archives(directory)
 m,base=cold(z['15422104222'],'experimental-index');idx=base['payload']
 dm,discovery=cold(z['15422104222'],'family-discovery');dis=discovery['payload']
 em,ev=cold(z['15422104222'],'evaluation-input')
 assert idx['fingerprint']=='112e53da525bfe428dc0316960ac00492df5f214f17406b371826845626050b2'
 assert base['input']==discovery['input'] and len(ev['rows'])==93
 plans={r['elementId']:r for r in idx['plans']}
 rz=z['15407835547'];receipt=load(rz,'stage45-results/receipt.json')
 assert len(receipt['results'])==len(plans)==24
 assert all((plans[r['elementId']]['familyId'],plans[r['elementId']]['form'])==(r['familyId'],r['form']) for r in receipt['results'])
 # Evidence-bearing rows stay in their locked archives. The locator column
 # identifies the original row, not a reconstruction of its source evidence.
 tmp=dbpath.with_suffix('.partial')
 if tmp.exists():raise ValueError('uncommitted database; inspect or remove explicitly')
 db=sqlite3.connect(tmp)
 db.executescript("""
 PRAGMA journal_mode=DELETE;
 PRAGMA synchronous=NORMAL;
 CREATE TABLE bucket(element TEXT,language TEXT,lemma TEXT,partmask INTEGER NOT NULL,
 PRIMARY KEY(element,language,lemma)) WITHOUT ROWID;
 CREATE TABLE origin(element TEXT,language TEXT,lemma TEXT,partition TEXT,artifact TEXT,member TEXT,locator TEXT,
 PRIMARY KEY(element,language,lemma,partition,artifact,member,locator)) WITHOUT ROWID;
 CREATE TABLE scope(id TEXT PRIMARY KEY,element TEXT,language TEXT,lemma TEXT,bucket TEXT,source TEXT);
 CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
 """)
 db.execute('BEGIN')
 counts=collections.Counter();bylang=collections.Counter();source_counts=collections.Counter();source_exclusive=collections.Counter()
 source_by_lang=collections.Counter();channels=collections.Counter();channel_exclusive=collections.Counter();overlap_channels=collections.Counter()
 per_reference=collections.defaultdict(set)
 reference_keys=collections.defaultdict(list)
 family_to_element={p['familyId']:e for e,p in plans.items() if p['familyId']}
 for r in ev['rows']:
  k=key(family_to_element[r['family']],r['language'],r['lemma']) if 'lemma' in r else None
  # Evaluation input stores IDs and scope retrieval, not necessarily spelling.
  # Resolve the original source row separately below when needed.
  if k:reference_keys[k].append(r['id'])
 refs=collections.defaultdict(list)
 for r in receipt['results']:
  for x in r['referenceRows']:refs[key(r['elementId'],x['language'],x['lemma'])].append(x)
 def put(k,part,artifact,member,locator):
  assert k[0] in plans
  bit=1<<PARTS.index(part)
  db.execute('INSERT INTO bucket VALUES(?,?,?,?) ON CONFLICT(element,language,lemma) DO UPDATE SET partmask=partmask|excluded.partmask',(*k,bit))
  db.execute('INSERT INTO origin VALUES(?,?,?,?,?,?,?)',(*k,part,artifact,member,str(locator)))
  counts[part]+=1
  bylang[(part,k[1])]+=1
 for f in dis['families']:
  for c in f['candidates']:
   put(key(f['elementId'],c['language'],c['lemma']),'integrated49','15422104222',dm,c['id'])
 for b in BUCKETS:
  for r in idx[b]:
   s=r['scope'];k=key(s['elementId'],s['language'],s['lemma'])
   db.execute('INSERT INTO scope VALUES(?,?,?,?,?,?)',(r['id'],*k,b,canon({'artifact':'15422104222','member':m,'id':r['id']})))
 assert db.execute('SELECT count(*) FROM scope').fetchone()[0]==151
 # Stream each family in its own bounded working set. Paths/tasks precede
 # candidate records in the archival format; reject any missing path.
 for r in receipt['results']:
  member='stage45-results/'+r['file'];tasks={};paths={};seen=0
  with gzip.GzipFile(fileobj=rz.open(member)) as f:
   for line,raw in enumerate(f,1):
    row=json.loads(raw);v=row['data'];kind=row['kind']
    if kind=='task':tasks[v['key']]=set(o['channel'] for o in v['origins'])
    elif kind=='path':
     cs=set(tasks.get(v.get('task'),()))
     if v.get('kind')=='morphology_source_claim':cs.add('morphological_source_claim')
     if v.get('kind')=='native_etymological_proposal':cs.add('etymological_source_claim')
     if v.get('kind')=='model_proposal':cs.add('language_model')
     paths[v['id']]=cs
    elif kind=='candidate':
     assert v['establishesMembership'] is False and v['establishesCorrespondence'] is False
     k=key(r['elementId'],v['language'],v['lemma'])
     put(k,'corpus45','15407835547',member,line);seen+=1
     src={o['source'] for o in v['observations']}
     cset=set()
     for p in v['paths']:cset.update(paths[p])
     for s in src:source_counts[s]+=1;source_by_lang[(s,k[1])]+=1
     if len(src)==1:source_exclusive[next(iter(src))]+=1
     for c in cset:channels[c]+=1
     if len(cset)==1:channel_exclusive[next(iter(cset))]+=1
     for a in sorted(cset):
      for b in sorted(cset):
       if a<b:overlap_channels[(a,b)]+=1
     for ref in refs.get(k,[]):per_reference[ref['id']].update(cset)
   assert seen==r['candidateWords'],(member,seen,r['candidateWords'])
  db.commit();db.execute('BEGIN')
 assert counts['corpus45']==receipt['candidateWords']
 # Morphology paths are keyed by native word ID; no unreviewed relationship
 # is converted into a direction or proof. Preserve every distinct word ID.
 mz=z['15406214989']
 with tempfile.TemporaryDirectory() as t:
  p=pathlib.Path(mz.extract('morph-candidates.sqlite',t))
  md=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)
  assert md.execute('PRAGMA quick_check').fetchone()[0]=='ok'
  for e,l,w,wid in md.execute('SELECT DISTINCT element,language,lemma,word_id FROM paths ORDER BY element,language,lemma,word_id'):
   put(key(e,l,w),'morph_formal45','15406214989','morph-candidates.sqlite',wid)
  md.close()
 mb=load(mz,'morph-branches.json')
 for i,p in enumerate(mb['paths']):
  t=p['target'];assert p['establishesMembership'] is False and p['establishesCorrespondence'] is False
  put(key(t['elementId'],t['language'],t['lemma']),'morph_branch45','15406214989','morph-branches.json',i)
 cz=z['15407347820'];context=load(cz,'context-corpus.json')
 for i,c in enumerate(context['candidates']):
  assert c['establishesMembership'] is False and c['establishesCorrespondence'] is False
  put(key(c['elementId'],c['language'],c['lemma']),'context45','15407347820','context-corpus.json',i)
 def scalar(q,args=()):return db.execute(q,args).fetchone()[0]
 masks=dict(db.execute('SELECT partmask,count(*) FROM bucket GROUP BY partmask'))
 overall=scalar('SELECT count(*) FROM bucket')
 base_count=scalar('SELECT count(*) FROM bucket WHERE partmask&1!=0')
 assert base_count==sum(len(f['candidates']) for f in dis['families'])
 assert scalar('SELECT count(*) FROM origin')==sum(counts.values())
 positive={}
 for k,rs in refs.items():
  row=db.execute('SELECT partmask FROM bucket WHERE element=? AND language=? AND lemma=?',k).fetchone()
  for ref in rs:
   if ref['membership']=='confirmed':positive[ref['id']]={'language':k[1],'element':k[0],'lemma':k[2],'mask':row[0] if row else 0,'corpusChannels':sorted(per_reference[ref['id']])}
 assert len(positive)==54
 source_metric={s:{'buckets':n,'exclusiveWithinCorpusPartition':source_exclusive[s]} for s,n in sorted(source_counts.items())}
 result={'schema':'interal-stage52-archive-overlay/1','base':BASE,'pins':PINS,'indexFingerprint':idx['fingerprint'],
  'plans':len(plans),'registeredFamilies':len(family_to_element),'buckets':overall,'baselineBuckets':base_count,
  'additionalBuckets':overall-base_count,'scopeDecisions':151,'workingPreserved':scalar("SELECT count(*) FROM scope WHERE bucket='working'"),
  'partitionNames':list(PARTS),'partitionMasks':{str(k):v for k,v in masks.items()},
  'partitionOriginCounts':dict(counts),'partitionBuckets':{p:sum(v for k,v in masks.items() if k&(1<<i)) for i,p in enumerate(PARTS)},
  'exclusivePartitions':{p:masks.get(1<<i,0) for i,p in enumerate(PARTS)},
  'byLanguage':{l:dict(db.execute('SELECT partmask,count(*) FROM bucket WHERE language=? GROUP BY partmask',(l,))) for l in LANGS},
  'sourcesWithinCorpusPartition':source_metric,'corpusSourceLanguage':{s:{l:source_by_lang[(s,l)] for l in LANGS} for s in source_counts},
  'corpusChannels':dict(channels),'corpusExclusiveChannels':dict(channel_exclusive),'corpusChannelPairOverlap':[{'a':a,'b':b,'count':n} for (a,b),n in sorted(overlap_channels.items())],
  'knownPositiveRows':positive,'knownPositivePerPartition':{p:sum(bool(r['mask']&(1<<i)) for r in positive.values()) for i,p in enumerate(PARTS)},
  'knownPositiveUnion':sum(bool(r['mask']) for r in positive.values()),
  'limitations':['Only recovered archive partitions; raw Wiktextract/GLeMM and local 4.5 union not recovered in this run.',
   'Source exclusivity is within corpus45; morphology database retains source-word locator, not full per-resource occurrence crosswalk.',
   'Candidate buckets are not scoped membership; no new membership, no absolute recall, no independent test.'],
  'productionChanged':False,'independentTestUsed':False}
 db.execute('INSERT INTO metadata VALUES(?,?)',('receipt',canon(result)))
 db.commit();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok';db.close()
 # Database is an experimental artifact; publish it once after validation.
 if dbpath.exists():raise ValueError('destination already exists')
 os.replace(tmp,dbpath);output(reportpath,result)
 print(canon({'buckets':overall,'baseline':base_count,'additional':overall-base_count,'positive':result['knownPositivePerPartition'],'dbSHA256':sha(dbpath),'elapsedSeconds':time.monotonic()-start}))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archives',type=pathlib.Path);p.add_argument('database',type=pathlib.Path);p.add_argument('report',type=pathlib.Path)
 a=p.parse_args();analyze(a.archives,a.database,a.report)
