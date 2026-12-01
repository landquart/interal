#!/usr/bin/env python3
"""Full GLeMM graph, stem and source-link retrieval union; proposal-only diagnostic."""
import array,bz2,collections,functools,hashlib,io,json,os,resource,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
from historical_links import Q,QUERIES,LANGS,CROSS,cross,norm,sha,canon,check
PINS={'glemm':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40','graph':'5bf9a0a39f672f9fb4e6c2dc6b17671d11bc4787dbfa6288246ee52dbb861629','store':'8ae0486ff1b17ea8c4b28fbc258e5e88789b5f4ff6f5298f4186f1503ed9ac7e','links':'c77ee261b55a2a2a0c3c4d53927944299c5654ca0f80c83091e67ad9b41b09bc','ru_search':'4e2445f61aaebe55b6fac7f4e2a1cfe4e88d4be37d8afa4a88b1f606de8aca80','de_search':'06c629a25c0a69bc60f16ab5e1077235fa3340130cb1638adc04fb28ccaa1c56'}
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè')); RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
def project(w):return ''.join(RU.get(c,c) for c in w) if w and all(c in RU or c in '- ' for c in w) else None
def nfc(w):return unicodedata.normalize('NFC',w)
def run(glemm,graph,store,links,ru_search,de_search,out):
 start=time.monotonic();paths={'glemm':glemm,'graph':graph,'store':store,'links':links,'ru_search':ru_search,'de_search':de_search}
 for k,p in paths.items():check(sha(p)==PINS[k],'pin '+k)
 out.mkdir(exist_ok=True,parents=True);target=out/'union.sqlite';part=out/'union.partial.sqlite';receipt=out/'report.json';pending=out/'report.partial'
 ident=canon({'sources':PINS,'queries':QUERIES,'code_sha256':sha(Path(__file__))})
 if target.exists() or pending.exists():
  rp=receipt if receipt.exists() else pending;r=json.loads(rp.read_text());db=target if target.exists() else part
  check(r['identity']==json.loads(ident) and sha(db)==r['database_sha256'],'published checkpoint')
  if db==part:os.replace(part,target)
  if rp==pending:os.replace(pending,receipt)
  print(canon({'resumed':True,'seconds':time.monotonic()-start}));return
 d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL')
 d.executescript('''create table if not exists meta(k text primary key,v text);create table if not exists done(language text primary key,payload text);create table if not exists carrier(language text,id integer,word text,pos text,component integer,seed_mask text,pair_mask text,stem_mask text,component_mask text,primary key(language,id),unique(language,word,pos)) without rowid;create table if not exists stem(language text,id integer,stem text,seed_mask text,primary key(language,id),unique(language,stem)) without rowid;create table if not exists source(id text primary key,language text,rows integer,sha256 text);create table if not exists edge(source_id text references source(id),line integer,language text,a integer,b integer,stem_id integer,primary key(source_id,line),foreign key(language,a) references carrier(language,id),foreign key(language,b) references carrier(language,id),foreign key(language,stem_id) references stem(language,id)) without rowid;''')
 old=d.execute("select v from meta where k='identity'").fetchone();check(old is None or old==(ident,),'checkpoint lock');d.execute('insert or ignore into meta values (?,?)',('identity',ident));d.commit()
 e=sqlite3.connect(f'file:{graph}?mode=ro',uri=True);s=sqlite3.connect(f'file:{store}?mode=ro',uri=True)
 with zipfile.ZipFile(glemm) as z:
  entries=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id'])
  for l in LANGS:
   if d.execute('select 1 from done where language=?',(l,)).fetchone():continue
   t=time.monotonic();nodes={};keys=[];parents=[];sizes=[];stems={};stemkeys=[];pairs=collections.defaultdict(int);edges=[];files=[];count=0
   def get(w,p):
    if not w:return None
    k=(w,p or '')
    if k not in nodes:nodes[k]=len(keys);keys.append(k);parents.append(len(parents));sizes.append(1)
    return nodes[k]
   def find(a):
    while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
    return a
   def join(a,b):
    if a is None or b is None:return
    a,b=find(a),find(b)
    if a==b:return
    if sizes[a]<sizes[b] or (sizes[a]==sizes[b] and a>b):a,b=b,a
    parents[b]=a;sizes[a]+=sizes[b]
   et=collections.defaultdict(int)
   for q,w in e.execute('select query,form from candidate where language=?',(l,)):et[nfc(w)]|=Q[q]
   patterns=collections.defaultdict(int)
   for q in QUERIES:
    for w in cross(q) if l=='ru' else [q]:patterns[w]|=Q[q]
   prefixes={w[:i] for w in patterns for i in range(1,len(w)+1)}
   @functools.lru_cache(maxsize=200000)
   def match(w):
    w=norm(w);mask=0
    for i in range(len(w)):
     for j in range(i+1,len(w)+1):
      p=w[i:j]
      if p not in prefixes:break
      mask|=patterns.get(p,0)
    return mask
   for item in entries:
    if LANG[item['language']]!=l:continue
    raw=z.read(item['path']);check(len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],'source hash');sid=item['id'];aarr=array.array('i');barr=array.array('i');starr=array.array('i')
    with bz2.BZ2File(io.BytesIO(raw)) as f:
     header=f.readline().rstrip(b'\r\n').split(b'\t');check(header[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'source header')
     for rawline in f:
      cols=rawline.rstrip(b'\r\n').decode('utf-8').split('\t');check(len(cols)==len(header),'row length');w1,p1,w2,p2=map(nfc,cols[:4]);a,b=get(w1,p1),get(w2,p2);join(a,b);st=cols[4]
      if st and st not in stems:stems[st]=len(stemkeys);stemkeys.append(st)
      aarr.append(-1 if a is None else a);barr.append(-1 if b is None else b);starr.append(stems[st] if st else -1)
      if l!='ru':
       m=match(w1)|match(w2)
       if m:
        if a is not None:pairs[a]|=m
        if b is not None:pairs[b]|=m
     count+=len(aarr);files.append((sid,l,len(aarr),item['sha256']));edges.append((sid,aarr,barr,starr))
   roots=[find(i) for i in range(len(keys))];comp=collections.defaultdict(int);seed=[];stemmask=collections.defaultdict(int);stemcarrier=collections.defaultdict(int)
   for i,(w,p) in enumerate(keys):
    m=match(w)|et.get(w,0)
    if l=='ru':m|=et.get(project(w),0)
    seed.append(m);comp[roots[i]]|=m
   for sid,aa,bb,ss in edges:
    for a,b,st in zip(aa,bb,ss):
     if st>=0:stemmask[st]|=(seed[a] if a>=0 else 0)|(seed[b] if b>=0 else 0)
   for sid,aa,bb,ss in edges:
    for a,b,st in zip(aa,bb,ss):
     if st>=0 and stemmask[st]:
      if a>=0:stemcarrier[a]|=stemmask[st]
      if b>=0:stemcarrier[b]|=stemmask[st]
   minids={}
   for i,r in enumerate(roots):
    if r not in minids or keys[i]<keys[minids[r]]:minids[r]=i
   with d:
    d.executemany('insert into carrier values (?,?,?,?,?,?,?,?,?)',((l,i,w,p,minids[roots[i]],hex(seed[i]),hex(pairs[i]),hex(stemcarrier[i]),hex(comp[roots[i]])) for i,(w,p) in enumerate(keys)))
    d.executemany('insert into stem values (?,?,?,?)',((l,i,w,hex(stemmask[i])) for i,w in enumerate(stemkeys)))
    d.executemany('insert into source values (?,?,?,?)',files)
    for sid,aa,bb,ss in edges:d.executemany('insert into edge values (?,?,?,?,?,?)',((sid,line,l,None if a<0 else a,None if b<0 else b,None if st<0 else st) for line,(a,b,st) in enumerate(zip(aa,bb,ss),2)))
    rr={'rows':count,'carriers':len(keys),'stems':len(stems),'components':len(minids),'seconds':time.monotonic()-t};d.execute('insert into done values (?,?)',(l,canon(rr)))
   print(l,canon(rr),flush=True)
   del nodes,keys,parents,sizes,roots,comp,seed,stemcarrier,stemmask,stems,stemkeys,edges,pairs,et,minids
 e.close();s.close()
 # Reference labels are loaded only after all complete GLeMM proposal tables have been committed.
 for alias,p in [('h',links),('r',ru_search),('e',de_search)]:d.execute('attach database ? as '+alias,(f'file:{p}?mode=ro',))
 d.execute('drop table if exists main.diagnostic');d.execute('create table main.diagnostic(language text,query text,word text,old_frequency integer,etymdb integer,wiki integer,link_exact integer,link_any integer,direct_pair integer,stem integer,component integer,primary key(language,query,word)) without rowid');d.execute('create index if not exists carrier_word on carrier(language,word)')
 # Aggregate spelling only for comparison; preserve POS/source identities in store.
 counts=collections.defaultdict(collections.Counter)
 with d:
  for l in LANGS:
   masks=collections.defaultdict(lambda:[0,0,0])
   for w,p,st,c in d.execute('select word,pair_mask,stem_mask,component_mask from carrier where language=?',(l,)):
    for i,v in enumerate((p,st,c)):masks[norm(w)][i]|=int(v,16)
   for q,w,f,et,rl,rd,el,ed,ex,an in d.execute('select r.query,r.word,r.frequency,r.etymdb,r.wiki_literal,r.wiki_derived,e.wiki_literal,e.wiki_derived,h.exact_link,h.any_link from r.diagnostic r join e.diagnostic e using(language,query,word) join h.diagnostic h using(language,query,word) where r.language=? order by r.query,r.word',(l,)):
    bit=Q[q];pair,stem,component=[bool(x&bit) for x in masks[w]];wiki=bool(rl or rd or el or ed);d.execute('insert into main.diagnostic values (?,?,?,?,?,?,?,?,?,?,?)',(l,q,w,f,et,int(wiki),ex,an,int(pair),int(stem),int(component)))
    c=counts[l];c['reference']+=1;c['baseline']+=bool(f or pair);c['prior_etym']+=bool(f or pair or et);c['prior_stem']+=bool(f or pair or et or stem);c['prior_component']+=bool(f or pair or et or component);c['new_without_closure']+=bool(f or pair or et or stem or wiki or an);c['new_with_closure']+=bool(f or pair or et or component or wiki or an);c['new_exact_without_closure']+=bool(f or pair or et or stem or wiki or ex)
 totals={k:sum(v[k] for v in counts.values()) for k in next(iter(counts.values()))};check(totals['reference']==5992 and totals['baseline']==4498 and totals['prior_etym']==4689 and totals['prior_stem']==4888 and totals['prior_component']==5032,'old baseline disagreement: '+str(totals))
 check(d.execute('select sum(rows) from source').fetchone()[0]==2802615 and d.execute('select count(*) from edge').fetchone()[0]==2802615,'source row counts');check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');rs=dict((l,json.loads(v)) for l,v in d.execute('select * from done'));d.close();report={'schema':'stage61-complete-retrieval-union/1','identity':json.loads(ident),'source_counts':rs,'diagnostic':dict(counts),'total':totals,'wall_seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_bytes':part.stat().st_size,'database_sha256':sha(part),'new_memberships':0,'scientific_acceptance':False}
 with pending.open('w') as f:f.write(canon(report)+'\n');f.flush();os.fsync(f.fileno())
 os.replace(part,target);os.replace(pending,receipt);print(canon(report))
if __name__=='__main__':run(*map(Path,sys.argv[1:9]))
