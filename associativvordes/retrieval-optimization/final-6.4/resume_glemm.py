from functools import lru_cache
import bz2,collections as C,gzip,hashlib,json,pathlib,sqlite3,time,unicodedata as U,zipfile,shutil
R=pathlib.Path('/mnt/data');O=R/'64_resume';D=O/'result';t=time.monotonic()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def nfc(s):return U.normalize('NFC',s)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
pins={R/'GLeMM-2.0-39502017(4).zip':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40',R/'Interal_native_experiment.zip':'cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220',R/'Interal_reference_projection.zip':'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1',D/'family-routes64-v2.sqlite':'dad466e34c233168d143558782bd8702c07c3aa34c5fddc70104dac2c26aaf91',D/'family-morphology64-v2.sqlite':'07c73c4848d2cc73b5d1b46637e7d0bcf137d7a3c3590498872a3418f4212d17',D/'experimental-index.sqlite':'328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef',R/'stage64_delta/retrieval-overlay-v2.sqlite':'1b1123802de980b407bc0353d34710596eea50a70b61104f935873eac5f4613a'}
for p,h in pins.items():need(sha(p)==h,'pin '+p.name)
print('all pins verified',flush=True)
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
@lru_cache(maxsize=200000)
def norm(w):
 w=''.join(RU.get(c,c) for c in nfc(w.strip().lower()))
 return ' '.join(nfc(''.join(c for c in U.normalize('NFD',w.replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)).split())
need(norm('Щёлкать')=='shchjolkat','normalizer')
with zipfile.ZipFile(R/'Interal_native_experiment.zip') as z:
 r=json.loads(z.read('receipt.json'));need(r['split']=='development' and not r['control_opened'],'scope');qs=sorted(r['query_stats']);Q={q:1<<i for i,q in enumerate(qs)};graph=C.defaultdict(int)
 with z.open('graph-routes.jsonl.gz') as f,gzip.GzipFile(fileobj=f) as g:
  for b in g:
   x=json.loads(b)
   if 'word'in x and x['channel'] in ('native_exact_graph','native_ancestor_expansion'):graph[x['language'],nfc(x['word'])]|=Q[x['query']]
base=sqlite3.connect(ro(D/'family-routes64-v2.sqlite'),uri=True);fixed=C.defaultdict(int);formal=C.defaultdict(int)
for q,ch,l,w,p in base.execute('select * from seed order by query,channel,language,form,proof'):
 if q not in Q or not w or l and l not in LANG.values():continue
 fixed[l,nfc(w)]|=Q[q];s=norm(w)
 if s:formal[l,s]|=Q[q]
def lookup(tab,l,w):return tab.get((l,w),0)|tab.get(('',w),0)
def records(z,a):
 with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
  h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'schema')
  for line,raw in enumerate(stream,2):
   x=raw.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'width');yield line,raw,[nfc(v) for v in x]
def masks(l,x):
 w,p,v,p2,s=x[:5];return lookup(fixed,l,w)|lookup(fixed,l,v)|lookup(fixed,l,s),graph.get((l,w),0)|graph.get((l,v),0),lookup(formal,l,norm(s)) if s else 0
p=O/'retrieval-overlay-v3.sqlite';resuming=p.exists();
if not resuming:shutil.copyfile(R/'stage64_delta/retrieval-overlay-v2.sqlite',p)
d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('pragma journal_mode=WAL');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-65536')
B=json.loads(sqlite3.connect(ro(R/'stage64_delta/retrieval-overlay-v2.sqlite'),uri=True).execute("select value from meta where key='channels'").fetchone()[0]);oldmask=sum(B.values());names=['glemm_exact_seed','glemm_native_endpoint','glemm_normalized_stem','glemm_shared_native_stem'];B.update({n:1<<(18+i) for i,n in enumerate(names)});B['legacy_v2_exact']=1<<22;need(len(set(B.values()))==len(B),'mask overlap')
counts={};paircount=C.Counter();inventory={}
with zipfile.ZipFile(R/'GLeMM-2.0-39502017(4).zip') as z:
 files=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);need(len(files)==12,'sources')
 for l in LANG.values():
  entries=[a for a in files if LANG[a['language']]==l];need(len(entries)==2,'two files');stems=C.defaultdict(int);inv=set();proposals=C.defaultdict(lambda:[0]*4);sources={}
  for a in entries:
   b=z.read(a['path']);need(len(b)==a['bytes'] and hashlib.sha256(b).hexdigest()==a['sha256'],'source pin');n=0
   for line,raw,x in records(z,a):
    n+=1;w,_,v,_,s=x[:5];inv.update(k for k in (w,v) if k);e,g,f=masks(l,x)
    if s and(e or g):stems[s]|=e|g
   sources[a['id']]=n
  if resuming and (O/(l+'-glemm-proposals.jsonl.gz')).exists() and d.execute('select 1 from proposal where language=? and mask & (15 << 18) <> 0 limit 1',(l,)).fetchone():
   nr=0
   with gzip.open(O/(l+'-glemm-routes.jsonl.gz'),'rt',encoding='utf8') as log:
    nr=sum(1 for _ in log)
   with gzip.open(O/(l+'-glemm-proposals.jsonl.gz'),'rt',encoding='utf8') as f:
    for row in map(json.loads,f):
     proposals[row['word']]=[int(m,16) for m in row['masks']]
     for ch,m in zip(names,proposals[row['word']]):paircount[ch]+=m.bit_count()
   inventory[l]=inv;counts[l]=dict(source_rows=sources,routed_rows=nr,distinct_carrier_spellings=len(inv),routed_spellings=len(proposals),seeded_stems=len(stems));print('RESUMED',l,js(counts[l]),flush=True);continue
  nr=0
  with gzip.open(O/(l+'-glemm-routes.jsonl.gz'),'wt',encoding='utf8',compresslevel=1) as log:
   for a in entries:
    for line,raw,x in records(z,a):
     w,_,v,_,s=x[:5];ms=(*masks(l,x),stems.get(s,0) if s else 0)
     if not any(ms):continue
     nr+=1
     for k in (w,v):
      if k:
       for i,m in enumerate(ms):proposals[k][i]|=m
     log.write(js(dict(language=l,source=a['id'],line=line,raw_sha256=hashlib.sha256(raw).hexdigest(),native_fields=x,masks=[hex(m) for m in ms]))+'\n')
  with d,gzip.open(O/(l+'-glemm-proposals.jsonl.gz'),'wt',encoding='utf8',compresslevel=1) as f:
   buf=[]
   for w,ms in sorted(proposals.items()):
    f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n');mq=C.defaultdict(int)
    for ch,m in zip(names,ms):
     paircount[ch]+=m.bit_count()
     while m:
      b=m&-m;mq[qs[b.bit_length()-1]]|=B[ch];m^=b
    buf.extend((q,l,w,m) for q,m in mq.items())
    if len(buf)>=20000:d.executemany('insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask',buf);buf.clear()
   d.executemany('insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask',buf)
  inventory[l]=inv;counts[l]=dict(source_rows=sources,routed_rows=nr,distinct_carrier_spellings=len(inv),routed_spellings=len(proposals),seeded_stems=len(stems));print(l,js(counts[l]),flush=True)
need(sum(sum(v['source_rows'].values()) for v in counts.values())==2802615,'GLeMM census')
base.execute('attach database ? as cat',(ro(D/'experimental-index.sqlite'),));base.execute('attach database ? as m',(ro(D/'family-morphology64-v2.sqlite'),));legacy=set()
for sql in ['select r.query,c.language,c.word from candidate_route r join cat.candidate c on c.id=r.candidate','select r.query,a.language,a.word from dictionary_route r join article a using(edition,line)','select r.query,o.language,o.lemma1 from m.route r join m.observation o using(source,line)','select r.query,o.language,o.lemma2 from m.route r join m.observation o using(source,line)']:
 for q,l,w in base.execute(sql):
  if q in Q and w:legacy.add((q,l,nfc(w)))
with d:
 d.executemany('insert into proposal values (?,?,?,?) on conflict(query,language,word) do update set mask=mask|excluded.mask',((q,l,w,B['legacy_v2_exact']) for q,l,w in sorted(legacy)));d.execute("update meta set value=? where key='channels'",(js(B),));d.execute('insert or replace into meta values (?,?)',('source_status_v3','all three original archives recovered and pinned; development-only; no canonical changes'));d.execute('insert or replace into meta values (?,?)',('glemm_archive_sha256',pins[R/'GLeMM-2.0-39502017(4).zip']))
with zipfile.ZipFile(R/'Interal_reference_projection.zip') as z:
 pre='projections/development/';b=z.read(pre+'families.jsonl');need(hashlib.sha256(b).hexdigest()==json.loads(z.read(pre+'SHA256SUMS.json'))['families.jsonl'],'family pin');fam={x['id']:x['element_id'] for x in map(json.loads,b.splitlines())}
with zipfile.ZipFile(R/'Interal_untyped_etymology.zip') as z:rr=list(map(json.loads,z.read('development-updated-audit.jsonl').splitlines()))
ct=C.Counter();bylang=C.defaultdict(C.Counter);byfam=C.defaultdict(C.Counter)
with (O/'development-v3-audit.jsonl').open('w',encoding='utf8') as f:
 for r in rr:
  q,l,w=fam[r['family']],r['language'],nfc(r['word']);m=d.execute('select mask from proposal where query=? and language=? and word=?',(q,l,w)).fetchone();m=m[0] if m else 0;old=bool(m&oldmask);g=bool(m&sum(B[n] for n in names));v=bool(m&B['legacy_v2_exact']);need(old==r['union_retrieved'],'prior hit mismatch');need(v==((q,l,w) in legacy),'baseline mismatch');state='previously_covered' if old else 'new_glemm' if g else 'restored_legacy' if v else 'not_found'
  for c in (ct,bylang[l],byfam[r['family']]):
   c['records']+=1;c['legacy_found']+=v;c['previous_found']+=old;c['glemm_found']+=g;c['old_legacy_overlap']+=v and old;c['union_found']+=bool(m);c[state]+=1;c['legacy_and_glemm']+=v and g;c['missing_with_glemm_carrier']+=not m and w in inventory[l]
  f.write(js(dict(r,legacy_v2_exact=v,glemm_channels=[n for n in names if m&B[n]],union_v3=bool(m),state_v3=state,glemm_carrier=w in inventory[l]))+'\n')
need(ct['records']==7108 and ct['legacy_found']==931 and ct['previous_found']==5041,'baseline census '+str(ct));d.execute('attach database ? as prior',(ro(R/'stage64_delta/retrieval-overlay-v2.sqlite'),));need(not d.execute('select query,language,word,mask from prior.proposal except select query,language,word,mask & ? from main.proposal',(oldmask,)).fetchone(),'old pairs lost');need(not d.execute('select * from prior.prior_decision except select * from main.prior_decision').fetchone(),'old decisions lost');need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');n=d.execute('select count(*) from proposal').fetchone()[0];d.commit();d.execute('pragma wal_checkpoint(TRUNCATE)');d.close();receipt=dict(schema='stage64-resumed-development/1',source_pins={x.name:h for x,h in pins.items()},counts=counts,glemm_candidate_pairs=paircount,legacy_distinct_pairs=len(legacy),candidate_pairs=n,development=ct,by_language=bylang,by_family=byfam,coverage=ct['union_found']/ct['records'],source_rows=2802615,old_masks_preserved=True,prior_decisions_preserved=True,sqlite_integrity_passed=True,control_opened=False,new_canonical_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t,db_sha256=sha(p));(O/'resume-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(js({k:receipt[k] for k in ('development','candidate_pairs','coverage','seconds','db_sha256')}),flush=True)
