"""Lossless stage-5.5 archive replay, not new linguistic adjudication."""
import argparse, hashlib, json, os, pathlib, resource, sqlite3, tempfile, time, zipfile, shutil
PINS={'base':'74377b278868f45d1bc0e3097bf4a7c29e2fd33660e8f33878f1d65bd14b93f3','delta':'938f66345898d802e9d1ae110737be93506ab42599c225dcdeedbcad0fde8416'}
SEED='interal-stage61-v1'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def run(base,delta,out,fraction=100,interrupt=0,reverse=False):
 start=time.monotonic(); out=pathlib.Path(out); out.parent.mkdir(parents=True,exist_ok=True)
 for k,p in [('base',base),('delta',delta)]:
  if sha(p)!=PINS[k]:raise ValueError('source-lock mismatch: '+k)
 with tempfile.TemporaryDirectory() as t:
  for p,n in [(base,'inventory.sqlite'),(delta,'delta.sqlite')]:
   with zipfile.ZipFile(p) as z,z.open(n) as src,open(pathlib.Path(t)/n,'wb') as dst:shutil.copyfileobj(src,dst)
  db=sqlite3.connect(out);db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA cache_size=-32768');db.execute('PRAGMA synchronous=FULL')
  for alias,n in [('b','inventory.sqlite'),('d','delta.sqlite')]:db.execute('ATTACH DATABASE ? AS '+alias,('file:'+str(pathlib.Path(t)/n)+'?mode=ro',))
  for alias in ['main','b','d']:
   if db.execute('PRAGMA '+alias+'.quick_check').fetchone()[0]!='ok':raise ValueError('corrupt '+alias)
  db.executescript('''CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL); CREATE TABLE IF NOT EXISTS done(element TEXT PRIMARY KEY); CREATE TABLE IF NOT EXISTS candidate(element TEXT,language TEXT,lemma TEXT,partmask INTEGER,delta_present INTEGER NOT NULL,PRIMARY KEY(element,language,lemma)) WITHOUT ROWID; CREATE TABLE IF NOT EXISTS origin_base(element TEXT,language TEXT,lemma TEXT,partition TEXT,artifact TEXT,member TEXT,locator TEXT,PRIMARY KEY(element,language,lemma,partition,artifact,member,locator)) WITHOUT ROWID; CREATE TABLE IF NOT EXISTS origin_delta(element TEXT,language TEXT,lemma TEXT,artifact TEXT,locator TEXT,PRIMARY KEY(element,language,lemma,artifact,locator)) WITHOUT ROWID; CREATE TABLE IF NOT EXISTS scope(id TEXT PRIMARY KEY,element TEXT,language TEXT,lemma TEXT,bucket TEXT,prior_bucket TEXT,payload TEXT); CREATE TABLE IF NOT EXISTS scope_base(id TEXT PRIMARY KEY,element TEXT,language TEXT,lemma TEXT,bucket TEXT,source TEXT);''')
  identity=canon({'pins':PINS,'seed':SEED,'schema':1});prev=db.execute("SELECT v FROM meta WHERE k='input'").fetchone()
  if prev and prev[0]!=identity:raise ValueError('checkpoint input mismatch')
  db.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('input',identity));db.commit()
  units=[r[0] for r in db.execute('SELECT element FROM b.bucket UNION SELECT element FROM d.candidate')];units.sort(key=lambda e:hashlib.sha256((SEED+'\0'+e).encode()).hexdigest()); chosen=units[:(len(units)*fraction+99)//100];order=chosen[::-1] if reverse else chosen
  existing={r[0] for r in db.execute('SELECT element FROM done')}
  if not existing.issubset(chosen):raise ValueError('checkpoint contains elements outside requested prefix')
  setup=time.monotonic()-start;timings=[]; skipped=0
  for e in order:
   if db.execute('SELECT 1 FROM done WHERE element=?',(e,)).fetchone():skipped+=1;continue
   s=time.monotonic()
   with db:
    db.execute('INSERT INTO candidate SELECT element,language,lemma,partmask,0 FROM b.bucket WHERE element=?',(e,))
    db.execute('INSERT INTO candidate SELECT element,language,lemma,NULL,1 FROM d.candidate WHERE element=? ON CONFLICT(element,language,lemma) DO UPDATE SET delta_present=1',(e,))
    db.execute('INSERT INTO origin_base SELECT * FROM b.origin WHERE element=?',(e,));db.execute('INSERT INTO origin_delta SELECT * FROM d.origin WHERE element=?',(e,));db.execute('INSERT INTO scope SELECT * FROM d.scope WHERE element=?',(e,));db.execute('INSERT INTO scope_base SELECT * FROM b.scope WHERE element=?',(e,))
    db.execute('INSERT INTO done VALUES (?)',(e,))
   timings.append({'element':e,'seconds':time.monotonic()-s})
   if interrupt and len(timings)==interrupt:
    db.close();return {'interrupted':True,'committedUnits':len(timings),'seconds':time.monotonic()-start}
  # Verify both directions; independent source rows, not self-comparison of counts.
  a=time.monotonic();tables={'candidate':'SELECT element,language,lemma FROM b.bucket UNION SELECT element,language,lemma FROM d.candidate','origin_base':'SELECT * FROM b.origin','origin_delta':'SELECT * FROM d.origin','scope':'SELECT * FROM d.scope','scope_base':'SELECT * FROM b.scope'};diff={}
  for name,query in tables.items():
   cols='element,language,lemma' if name=='candidate' else '*'; source='SELECT * FROM ('+query+') WHERE element IN (SELECT element FROM done)'; target='SELECT '+cols+' FROM '+name
   diff[name]=[db.execute('SELECT count(*) FROM ('+source+' EXCEPT '+target+')').fetchone()[0],db.execute('SELECT count(*) FROM ('+target+' EXCEPT '+source+')').fetchone()[0]]
  if any(any(v) for v in diff.values()):raise ValueError('loss or duplication: '+str(diff))
  masks=db.execute('SELECT count(*) FROM candidate c JOIN b.bucket b USING(element,language,lemma) WHERE c.partmask IS NOT b.partmask').fetchone()[0];assert masks==0
  flags=db.execute('SELECT count(*) FROM candidate c WHERE c.delta_present != EXISTS(SELECT 1 FROM d.candidate d WHERE (d.element,d.language,d.lemma)=(c.element,c.language,c.lemma))').fetchone()[0];assert flags==0
  counts={n:db.execute('SELECT count(*) FROM '+n).fetchone()[0] for n in tables};bylang=dict(db.execute('SELECT language,count(*) FROM candidate GROUP BY language'));status=dict(db.execute('SELECT bucket,count(*) FROM scope GROUP BY bucket'));completed=[r[0] for r in db.execute('SELECT element FROM done ORDER BY element')];db.close()
  return {'archiveReplayOnly':True,'productionChanged':False,'denominatorOpen':None,'recoveredElements':len(units),'requestedRecoveredPercent':fraction,'completedElements':completed,'counts':counts,'byLanguage':bylang,'scopeStatus':status,'diff':diff,'maskMismatches':masks,'deltaFlagMismatches':flags,'setupSeconds':setup,'validationSeconds':time.monotonic()-a,'wallSeconds':time.monotonic()-start,'perElement':timings,'skipped':skipped,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'outputBytes':out.stat().st_size}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('delta');p.add_argument('out');p.add_argument('--fraction',type=int,choices=[1,5,25,100],default=100);p.add_argument('--interrupt',type=int,default=0);p.add_argument('--reverse',action='store_true');a=p.parse_args();print(canon(run(a.base,a.delta,a.out,a.fraction,a.interrupt,a.reverse)))
