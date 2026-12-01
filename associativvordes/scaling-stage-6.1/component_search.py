#!/usr/bin/env python3
"""Complete connected-component proposal search over pinned GLeMM pairs.
Source-native carriers are not canonical lexical identities; graph closure is
retrieval only, not a directional derivation or family membership proof.
"""
import argparse, csv, hashlib, json, sqlite3, time, resource, unicodedata, zipfile
from collections import defaultdict, Counter
from pathlib import Path
LANGS=('en','de','fr','es','it','ru')
PINS={'glemm':'608e2113ddff022916ebe06aa07b153a836b96b47f931bdfd28b37405cc698ff','graph':'5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629','register':'5ee25321c63f078effe948b4fb991586ef7c46b41d27240d1869d4d6bdef835b'}
FREQ={'de':(15479277879,'0d2d54f7183454ca15d070b436c998d66bb658728b5ba16c21db8fca8574af79'),'es':(15479231929,'cf31c8fd28500ffc4a6e632871996817222b1dea0661ea11eaf3b843247e2655'),'it':(15479096854,'daf691d15fc11a6026e60e28f057a8a8f32de9ba592b9fea11cd0f32703619a3'),'fr':(15478532943,'2a9c1e9310bc1a95d4096eb9f680d459d62bde2bb84c05279169fc2f2ed71ffd'),'en':(15478272781,'29de5239eb34704a2293360b780bd4bf50d99d3a8291f8f96bf38921adfe10e1'),'ru':(15477338731,'27dc173a1381d72139cc05a124035e7d321f81e918869b498fb7859fed95ede6')}
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè')); RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']}
assert len(RU)==33
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(w):return unicodedata.normalize('NFC',w)
def norm(w):return nfc(w).lower()
def project(w):
 w=nfc(w)
 if not w or any(c not in RU and c not in '- ' for c in w):return None
 return ''.join(RU.get(c,c) for c in w)
def cross(q):
 out=['']
 for c in q:
  if c not in CROSS:return []
  out=[a+b for a in out for b in CROSS[c]]
 return sorted(set(out))
def openro(p):return sqlite3.connect(f'file:{p}?mode=ro',uri=True)
def run(glemm,graph,registry_doc,registry_tsv,archives,queries_path,output,language=None):
 start=time.monotonic();output.mkdir(parents=True,exist_ok=True)
 for k,p in [('glemm',glemm),('graph',graph),('register',registry_doc)]:
  if sha(p)!=PINS[k]:raise ValueError('input pin '+k)
 # Verify the exact embedded xz-base64 reference against its declared hash.
 import base64,lzma,xml.etree.ElementTree as ET
 with zipfile.ZipFile(registry_doc) as doc:
  root=ET.fromstring(doc.read('customXml/interal_review10.xml'))
  entries=[x for x in root if x.get('name')=='registry_review13.tsv']
  if len(entries)!=1 or entries[0].get('encoding')!='xz-base64':raise ValueError('missing embedded register')
  raw=lzma.decompress(base64.b64decode(entries[0].text))
  if hashlib.sha256(raw).hexdigest()!=entries[0].get('sha256') or hashlib.sha256(raw).hexdigest()!=sha(registry_tsv):raise ValueError('reference pin')
 queries=json.loads(queries_path.read_text())['forms'];assert len(queries)==len(set(queries))==75
 qindex={q:i for i,q in enumerate(queries)};qmask={q:1<<i for q,i in qindex.items()}
 fpaths={l:archives/f'github-actions-artifact-{a}.zip' for l,(a,_) in FREQ.items()}
 for l,p in fpaths.items():
  if sha(p)!=FREQ[l][1]:raise ValueError('frequency artifact pin '+l)
 identity=json.dumps({'pins':PINS,'frequency':FREQ,'queries':queries,'reference_tsv':sha(registry_tsv),'implementation_sha256':sha(Path(__file__))},sort_keys=True)
 target=output/'components.sqlite';d=sqlite3.connect(target)
 d.executescript('''PRAGMA cache_size=-32768;PRAGMA synchronous=FULL;
 CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS query(id TEXT PRIMARY KEY,bit INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS carrier(language TEXT,lemma TEXT,pos TEXT,component TEXT,PRIMARY KEY(language,lemma,pos)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS component(language TEXT,id TEXT,size INTEGER,query_mask TEXT,PRIMARY KEY(language,id)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS seed(language TEXT,lemma TEXT,pos TEXT,query TEXT,channel TEXT,native_id TEXT,PRIMARY KEY(language,lemma,pos,query,channel,native_id)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS done(language TEXT PRIMARY KEY,receipt TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS reference_diagnostic(language TEXT,query TEXT,word TEXT,reference_ids TEXT,frequency INTEGER,etymdb INTEGER,glemm_literal INTEGER,glemm_component INTEGER,previous_glemm_pair INTEGER,PRIMARY KEY(language,query,word)) WITHOUT ROWID;''')
 prev=d.execute("SELECT value FROM meta WHERE key='input'").fetchone()
 if prev and prev[0]!=identity:raise ValueError('checkpoint incompatible')
 d.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('input',identity));d.executemany('INSERT OR IGNORE INTO query VALUES (?,?)',qindex.items());d.commit()
 g=openro(glemm);e=openro(graph);refs={l:defaultdict(list) for l in LANGS}
 with registry_tsv.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f,delimiter='\t'):
   if r['family'] in qindex and r['current_status']=='confirmed':refs[r['language']][(r['family'],norm(r['word']))].append(r['id'])
 for l in ((language,) if language else LANGS):
  if d.execute('SELECT 1 FROM done WHERE language=?',(l,)).fetchone():continue
  t=time.monotonic();nodes={};keys=[];parents=[];size=[]
  def get(w,p):
   k=(w,p or '')
   if k in nodes:return nodes[k]
   i=len(keys);nodes[k]=i;keys.append(k);parents.append(i);size.append(1);return i
  def find(a):
   while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
   return a
  def union(a,b):
   a,b=find(a),find(b)
   if a==b:return
   if size[a]<size[b] or (size[a]==size[b] and a>b):a,b=b,a
   parents[b]=a;size[a]+=size[b]
  row_count=0;paired=0
  for w1,p1,w2,p2 in g.execute('SELECT lemma1,cat1,lemma2,cat2 FROM observation WHERE language=?',(l,)):
   row_count+=1;a=get(w1,p1) if w1 else None;b=get(w2,p2) if w2 else None
   if a is not None and b is not None:union(a,b);paired+=1
  roots=[find(i) for i in range(len(keys))];mins={}
  for i,r in enumerate(roots):
   if r not in mins or keys[i]<keys[mins[r]]:mins[r]=i
  # Stable within this source revision and independent of processing order.
  ids={r:hashlib.sha256(json.dumps([l,*keys[i]],ensure_ascii=False,separators=(',',':')).encode()).hexdigest() for r,i in mins.items()}
  # Only approved retrieval spelling variants, not canonical lexical merges.
  etym=defaultdict(list);etymref=defaultdict(int)
  for q,i,w in e.execute('SELECT query,native_id,form FROM candidate WHERE language=?',(l,)):
   etym[nfc(w)].append((q,i));etymref[norm(w)]|=qmask[q]
  literals=defaultdict(int);patterns=defaultdict(set)
  for q in queries:
   for form in cross(q) if l=='ru' else [q]:patterns[form].add(q)
  prefixes={p[:i] for p in patterns for i in range(1,len(p)+1)}
  from functools import lru_cache
  @lru_cache(maxsize=100000)
  def match(w):
   w=norm(w);out=set()
   for i in range(len(w)):
    for j in range(i+1,len(w)+1):
     p=w[i:j]
     if p not in prefixes:break
     out.update(patterns.get(p,()))
   return tuple(sorted(out))
  masks=defaultdict(int);direct=defaultdict(int);seed_rows=0
  with d:
   for i,(w,p) in enumerate(keys):
    root=roots[i];local=set((q,'literal_cross_script' if l=='ru' else 'literal','') for q in match(w));direct[norm(w)]|=sum(qmask[q] for q in match(w))
    local.update((q,'etymdb_exact',n) for q,n in etym.get(nfc(w),()))
    if l=='ru':
     pr=project(w)
     if pr is not None:local.update((q,'etymdb_source_transliteration',n) for q,n in etym.get(pr,()))
    for q,channel,n in sorted(local):
     masks[root]|=qmask[q];d.execute('INSERT INTO seed VALUES (?,?,?,?,?,?)',(l,w,p,q,channel,n));seed_rows+=1
   d.executemany('INSERT INTO component VALUES (?,?,?,?)',((l,ids[r],size[r],hex(masks[r])) for r in sorted(ids)))
   d.executemany('INSERT INTO carrier VALUES (?,?,?,?)',((l,w,p,ids[roots[i]]) for i,(w,p) in enumerate(keys)))
   comp=defaultdict(int)
   for i,(w,p) in enumerate(keys):comp[norm(w)]|=masks[roots[i]]
   # Compare after discovery, only with the working registry's existing labels.
   f_hits=defaultdict(int);f_count=0
   with zipfile.ZipFile(fpaths[l]) as z,z.open(l+'.jsonl') as stream:
    for line in stream:
     q,w,mask=json.loads(line);f_count+=1;k=(q,norm(w))
     if k in refs[l]:f_hits[k]|=mask
   # previous GLeMM direct-pair proposal channel is computed from all rows,
   # preserving the old Latin-literal behavior for comparability.
   pair_hits=set()
   if l!='ru':
    for w1,w2 in g.execute('SELECT lemma1,lemma2 FROM observation WHERE language=?',(l,)):
     qs=set(match(w1 or ''))|set(match(w2 or ''))
     for w in (w1,w2):
      if w:
       for q in qs:
        k=(q,norm(w))
        if k in refs[l]:pair_hits.add(k)
   data=[]
   for (q,w),ri in sorted(refs[l].items()):
    b=qmask[q];et=bool(etymref[w]&b)
    if l=='ru':
     pr=project(w);et=et or bool(pr is not None and etymref[pr]&b)
    data.append((l,q,w,json.dumps(ri),int(bool(f_hits[q,w])),int(et),int(bool(direct[w]&b)),int(bool(comp[w]&b)),int((q,w) in pair_hits)))
   d.executemany('INSERT INTO reference_diagnostic VALUES (?,?,?,?,?,?,?,?,?)',data)
   receipt={'language':l,'source_rows':row_count,'paired_rows':paired,'carriers':len(keys),'components':len(ids),'largest_component':max(size[r] for r in ids),'seed_rows':seed_rows,'candidate_spelling_query_pairs':sum(x.bit_count() for x in comp.values()),'frequency_candidate_rows':f_count,'reference_carriers':len(data),'old_union_hits':sum(bool(x[4] or x[8]) for x in data),'etymdb_hits':sum(x[5] for x in data),'component_hits':sum(x[7] for x in data),'new_union_hits':sum(bool(x[4] or x[5] or x[7] or x[8]) for x in data),'seconds':time.monotonic()-t}
   d.execute('INSERT INTO done VALUES (?,?)',(l,json.dumps(receipt,sort_keys=True)))
  print(json.dumps(receipt),flush=True)
  del nodes,keys,parents,size,roots,ids,mins,etym,etymref,literals,patterns,prefixes,masks,direct,comp,data
 g.close();e.close();assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 receipts=[json.loads(r[0]) for r in d.execute('SELECT receipt FROM done ORDER BY language')]
 if len(receipts)!=6:
  print('checkpoint saved: '+','.join(r['language'] for r in receipts),flush=True);d.close();return
 assert sum(r['source_rows'] for r in receipts)==2802615
 assert not d.execute('SELECT 1 FROM carrier a LEFT JOIN component b ON a.language=b.language AND a.component=b.id WHERE b.id IS NULL LIMIT 1').fetchone()
 report={'schema':'stage61-component-proposal-search/1','scope':'full GLeMM endpoint connected-component proposal closure, plus EtymDB spelling/projection and prior frequency retrieval; no new membership, model, or linguistic identity asserted','by_language':receipts,'totals':{k:sum(r[k] for r in receipts) for k in ('source_rows','carriers','components','seed_rows','candidate_spelling_query_pairs','frequency_candidate_rows','reference_carriers','old_union_hits','new_union_hits')},'independent_quality_metrics':None,'input_identity':json.loads(identity),'seconds':time.monotonic()-start,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 d.close();report['database_sha256']=sha(target);report['database_bytes']=target.stat().st_size
 tmp=output/'report.partial';tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');tmp.replace(output/'report.json');print(json.dumps(report),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('glemm','graph','registry_doc','registry_tsv','archives','queries','output')];p.add_argument('--language',choices=LANGS);a=p.parse_args();run(a.glemm,a.graph,a.registry_doc,a.registry_tsv,a.archives,a.queries,a.output,a.language)
