#!/usr/bin/env python3
"""Full DE edition source-only proposal search on fixed 75 diagnostic queries."""
import base64,collections,csv,functools,gzip,hashlib,io,json,lzma,os,resource,sqlite3,sys,time,unicodedata,xml.etree.ElementTree as ET,zipfile
from pathlib import Path
from compile_readings import sha,canon
RU=dict(zip("абвгдежзийклмнопрстуфхцчшыэ","abvgdežzijklmnoprstufxcčšyè")); RU.update({"ё":"jo","щ":"šč","ю":"ju","я":"ja","ь":"ĭ","ъ":"ŭ"})
QUERIES='audi senti mori aperi veni act adapt anthrop archae auto bio cap chron col cord corpor creat cura dat em fer fid flect fract fug gastr gen geo graph human hydr ject lact log loqu luc magn mater mensur metr micro migr min mit morph mut nat nov oper pass path patr phon phot press psych punct quer rect rupt sci scop solv spect sta strict tang techn tect tele text therm tract vers volv'.split()
assert len(QUERIES)==75
CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']}
LANGS=('en','de','fr','es','it','ru'); Q={q:1<<i for i,q in enumerate(QUERIES)}
FREQ={'de':(15479277879,'0d2d54f7183454ca15d070b436c998d66bb658728b5ba16c21db8fca8574af79'),'es':(15479231929,'cf31c8fd28500ffc4a6e632871996817222b1dea0661ea11eaf3b843247e2655'),'it':(15479096854,'daf691d15fc11a6026e60e28f057a8a8f32de9ba592b9fea11cd0f32703619a3'),'fr':(15478532943,'2a9c1e9310bc1a95d4096eb9f680d459d62bde2bb84c05279169fc2f2ed71ffd'),'en':(15478272781,'29de5239eb34704a2293360b780bd4bf50d99d3a8291f8f96bf38921adfe10e1'),'ru':(15477338731,'27dc173a1381d72139cc05a124035e7d321f81e918869b498fb7859fed95ede6')}
PINS={'archive':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','graph':'5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629','wiki':'fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443','registry':'5ee25321c63f078effe948b4fb991586ef7c46b41d27240d1869d4d6bdef835b'}
def norm(w):return unicodedata.normalize('NFC',w).lower()
def cross(q):
 out=['']
 for c in q:
  if c not in CROSS:return []
  out=[a+b for a in out for b in CROSS[c]]
 return sorted(set(out))
def run(archive,graph,wiki,registry,archives,out):
 start=time.monotonic()
 for k,p in [('archive',archive),('graph',graph),('wiki',wiki),('registry',registry)]:assert sha(p)==PINS[k],k
 out.mkdir(parents=True,exist_ok=True);target=out/'proposals.sqlite';part=out/'proposals.partial.sqlite';report=out/'report.json';pending=out/'report.partial'
 identity={'pins':PINS,'queries':QUERIES,'frequency':FREQ,'code':sha(Path(__file__))}
 # Canonicalize JSON tuple/list representation before comparison.
 identity=json.loads(canon(identity))
 if target.exists() or pending.exists():
  rpath=report if report.exists() else pending;r=json.loads(rpath.read_text());dbpath=target if target.exists() else part
  assert r['identity']==identity and sha(dbpath)==r['database_sha256']
  if dbpath==part:os.replace(part,target)
  if rpath==pending:os.replace(pending,report)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 if part.exists():raise ValueError('incomplete diagnostic; retain it and rerun in a fresh directory')
 e=sqlite3.connect(f'file:{graph}?mode=ro',uri=True);w=sqlite3.connect(f'file:{wiki}?mode=ro',uri=True);d=sqlite3.connect(part)
 d.executescript('''create table edge(line integer,slot integer,language text,source_word text,target_word text,payload text,seed_mask text,primary key(line,slot)) without rowid;create table proposal(language text,word text,literal_mask text,etymdb_mask text,derived_mask text,primary key(language,word)) without rowid;create table diagnostic(language text,query text,word text,reference_ids text,frequency integer,etymdb integer,wiki_literal integer,wiki_derived integer,primary key(language,query,word)) without rowid;''')
 etym={l:collections.defaultdict(int) for l in LANGS}
 for q,l,word in e.execute('select query,language,form from candidate'):etym[l][norm(word)]|=Q[q]
 patterns={l:{} for l in LANGS};prefix={l:set() for l in LANGS}
 for l in LANGS:
  for q in QUERIES:
   for p in (cross(q) if l=='ru' else [q]):patterns[l][p]=patterns[l].get(p,0)|Q[q];prefix[l].update(p[:i] for i in range(1,len(p)+1))
 @functools.lru_cache(maxsize=200000)
 def literal(l,word):
  mask=0
  for i in range(len(word)):
   for j in range(i+1,len(word)+1):
    p=word[i:j]
    if p not in prefix[l]:break
    mask|=patterns[l].get(p,0)
  return mask
 def et(l,word):
  mask=etym[l].get(word,0)
  if l=='ru' and word and all(c in RU or c in '- ' for c in word):mask|=etym[l].get(''.join(RU.get(c,c) for c in word),0)
  return mask
 proposals={l:{} for l in LANGS}
 def add(l,word,m=0):
  a=literal(l,word);b=et(l,word)
  if a or b or m:
   row=proposals[l].setdefault(word,[a,b,0]);row[2]|=m
  return a|b
 for l,word in w.execute('select distinct language,word from record'):add(l,norm(word))
 # Read exact source records and retain every derived slot, including nonword slots.
 expected={line:(l,word,n,h) for line,l,word,n,h in w.execute('select line,language,word,derived,raw_sha256 from record where derived>0')}
 total=0;bad=0;edges=[]
 with gzip.open(archive,'rb') as f:
  for line,raw in enumerate(f,1):
   if line not in expected:continue
   l,word,n,h=expected[line];assert hashlib.sha256(raw).hexdigest()==h;r=json.loads(raw);assert len(r['derived'])==n;source=norm(word)
   for i,item in enumerate(r['derived']):
    total+=1;v=item.get('word') if isinstance(item,dict) else None;target_word=norm(v) if isinstance(v,str) else None;mask=0
    if target_word and item.get('lang_code',l)==l:
     mask=add(l,source)|add(l,target_word);add(l,source,mask);add(l,target_word,mask)
    else:bad+=1
    edges.append((line,i,l,word,v if isinstance(v,str) else None,canon(item),hex(mask)))
   if len(edges)>10000:
    with d:d.executemany('insert into edge values (?,?,?,?,?,?,?)',edges)
    edges.clear()
 with d:
  d.executemany('insert into edge values (?,?,?,?,?,?,?)',edges)
  for l in LANGS:d.executemany('insert into proposal values (?,?,?,?,?)',((l,v,*map(hex,m)) for v,m in sorted(proposals[l].items())))
 assert total==232084
 discovery=time.monotonic()-start
 # Reference labels are opened only after the proposal tables have been committed.
 with zipfile.ZipFile(registry) as z:
  x=next(x for x in ET.fromstring(z.read('customXml/interal_review10.xml')) if x.get('name')=='registry_review13.tsv');raw=lzma.decompress(base64.b64decode(x.text));assert hashlib.sha256(raw).hexdigest()==x.get('sha256')=='3a9bbad2d473b9d7a05c28710cddeabec7da2e3d89e24bb957d45a0ed8fb774c'
 refs={l:collections.defaultdict(list) for l in LANGS}
 for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter='\t'):
  if r['family'] in Q and r['current_status']=='confirmed':refs[r['language']][r['family'],norm(r['word'])].append(r['id'])
 result={}
 for l in LANGS:
  ident,pin=FREQ[l];p=archives/f'github-actions-artifact-{ident}.zip';assert sha(p)==pin;freq=set()
  with zipfile.ZipFile(p) as z,z.open(l+'.jsonl') as f:
   for line in f:
    q,word,mask=json.loads(line);k=q,norm(word)
    if k in refs[l]:freq.add(k)
  rows=[]
  for (q,word),ids in sorted(refs[l].items()):
   bit=Q[q];a,b,c=proposals[l].get(word,(0,0,0));rows.append((l,q,word,canon(ids),int((q,word) in freq),int(bool(et(l,word)&bit)),int(bool(a&bit)),int(bool(c&bit))))
  with d:d.executemany('insert into diagnostic values (?,?,?,?,?,?,?,?)',rows)
  result[l]={'reference':len(rows),'frequency':sum(x[4] for x in rows),'frequency_etymdb':sum(bool(x[4] or x[5]) for x in rows),'with_wiki_literal':sum(bool(x[4] or x[5] or x[6]) for x in rows),'with_wiki_derived':sum(bool(x[4] or x[5] or x[6] or x[7]) for x in rows),'wiki_proposal_pairs':sum((a|b|c).bit_count() for a,b,c in proposals[l].values()),'derived_pairs':sum(c.bit_count() for a,b,c in proposals[l].values())}
 assert sum(v['reference'] for v in result.values())==5992;assert d.execute('pragma integrity_check').fetchone()[0]=='ok';d.close();w.close();e.close()
 r={'schema':'stage61-wiki-derived-search/1','identity':identity,'native_derived_slots':total,'nonword_or_cross_language_slots':bad,'languages':result,'totals':{k:sum(v[k] for v in result.values()) for k in next(iter(result.values()))},'discovery_seconds':discovery,'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_sha256':sha(part),'database_bytes':part.stat().st_size,'membership_claims':0,'independent_quality':None}
 with pending.open('w') as f:f.write(canon(r)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,report);print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:7]))
