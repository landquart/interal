#!/usr/bin/env python3
"""Candidate-only graph closure on retained source records, without reference labels."""
import collections as C,gzip,hashlib,json,pathlib as P,re,sqlite3,sys,time,unicodedata as U,zipfile,resource
LANG={'en','de','fr','es','it','ru'}; HIST={'la','grc'}; ALL=LANG|HIST
MAP={'latein':'la','латинский':'la','латинский язык':'la','altgriechisch':'grc','древнегреческий':'grc','древнегреческий язык':'grc'}
ORIGIN=re.compile(r'происходит от|\bиз\b|\bот\b|восходит|образован|производн|entlehnt|ableitung|abgeleitet|gebildet|zusammensetz|erbwort|zurückführ|stammt|\bvon\b|\bzu dem\b|\bzu der\b',re.I)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def key(l,w):
 w=U.normalize('NFC',w.strip())
 if l in HIST:
  w=''.join(c for c in U.normalize('NFD',w.casefold()) if not U.combining(c))
  if l=='la':w=w.replace('j','i').replace('v','u')
 return l,w
def typed(x):
 if not isinstance(x,list) or len(x)!=2 or not all(isinstance(s,str) for s in x):return None
 page,_,frag=x[1].partition('#');m=re.search(r'\(([^()]*)\)\s*$',frag);l=MAP.get((m.group(1) if m else frag).casefold().strip())
 return key(l,page) if l and page else None
def closure(adj,starts):
 prev={n:(None,None,0) for n in sorted(starts)};todo=C.deque(prev)
 while todo:
  src=todo.popleft()
  for dst,eid in adj.get(src,()):
   if dst not in prev:prev[dst]=(src,eid,prev[src][2]+1);todo.append(dst)
 return prev
def main(db,hist,prov1,prov2,out):
 t=time.monotonic();out=P.Path(out);out.mkdir(parents=True,exist_ok=True);target=out/'chain-overlay.sqlite'
 if target.exists():raise ValueError('refusing overwrite')
 pins={k:sha(v) for k,v in zip(('db','historical','prov1','prov2'),(db,hist,prov1,prov2))};assert pins=={'db':'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','historical':'867cbfb5dd10ef0e70753183d0499dfbc9d534a8b954f2e7c1f84520a80114d0','prov1':'d62c9a3de53628816a902e3228a3e885379b954cd528238d536b52e3766da3b2','prov2':'07edce4ff86193ed1933ef7a8abfbc7ae34efa9848f9bf62dec6321569e2ba04'}
 base=sqlite3.connect(P.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);qs=[x[0] for x in base.execute('select id from query order by id')];assert len(qs)==189
 adj=C.defaultdict(list);edges=[];seeds=C.defaultdict(dict);counts=C.Counter();nodes={};nodeids=[]
 def node(k):
  if k not in nodes:nodes[k]=len(nodeids);nodeids.append(k)
  return nodes[k]
 def edge(src,dst,kind,loc,slot,raw):
  if src==dst or not src[1] or not dst[1]:return
  s,d=node(src),node(dst);i=len(edges);edges.append((i,s,d,kind,*loc,slot,js(raw)));adj[s].append((d,i));counts[kind]+=1
 def seed(q,k,ref):
  if k[1]:seeds[q].setdefault(node(k),js(ref))
 def read_hist():
  for row in map(json.loads,gzip.open(hist,'rt')):yield row,row['article']
 historical_keys={key(r['lang_code'],r['word']) for _,r in read_hist() if r.get('lang_code') in HIST and isinstance(r.get('word'),str)}
 with zipfile.ZipFile(prov2) as z:
  for b in z.open('64_resume/compound/historical-anchor-evidence.jsonl'):
   r=json.loads(b);m=int(r.get('initial','0x0'),16)
   while m:
    bit=m&-m;m-=bit;seed(qs[bit.bit_length()-1],key(r['language'],r['word']),['historical_anchor',r['edition'],r['line'],r['raw_sha256'],r['initial_reasons']])
 for row,r in read_hist():
  l,w=r.get('lang_code'),r.get('word')
  if l not in HIST or not isinstance(w,str):continue
  counts['historical_articles']+=1;s=key(l,w);loc=(row['edition'],row['line'],row['raw_sha256']);ts=r.get('etymology_texts',[]);ts=[ts] if isinstance(ts,str) else ts or []
  if any(isinstance(v,str) and ORIGIN.search(v) for v in [*ts,r.get('etymology_text','')]):
   for i,x in enumerate(r.get('etymology_links',[])):
    k=typed(x)
    if k in historical_keys:edge(k,s,'historical_typed_origin',loc,i,x)
  for field in ('derived','descendants'):
   for i,x in enumerate(r.get(field,[])):
    if not isinstance(x,dict) or not isinstance(x.get('word'),str):continue
    dl=x.get('lang_code',l if field=='derived' else None)
    if dl in ALL:edge(s,key(dl,x['word']),'historical_'+field,loc,i,x)
 print('historical graph',len(edges),len(seeds),flush=True)
 with zipfile.ZipFile(prov1) as z,gzip.GzipFile(fileobj=z.open('64_resume/general/dictionary-routes.jsonl.gz')) as f:
  for b in f:
   r=json.loads(b);l=r['language'];s=key(l,r['word']);loc=(r['edition'],r['line'],r['raw_sha256']);counts['retained_general_articles']+=1
   for i,v in r.get('derived',[]):edge(s,key(l,v),'modern_derived',loc,i,v)
   for i,x,dl,*_ in r.get('links',[]):
    if dl not in ALL:continue
    k=typed(x) if dl in HIST else key(dl,x[1].split('#',1)[0])
    if k and (dl in LANG or k in historical_keys):edge(k,s,'retained_typed_link',loc,i,x)
 print('general graph',len(edges),flush=True)
 with zipfile.ZipFile(prov2) as z,gzip.GzipFile(fileobj=z.open('64_resume/compound/dictionary-routes.jsonl.gz')) as f:
  for b in f:
   r=json.loads(b);counts['retained_compound_articles']+=1;s=key(r['language'],r['word']);loc=(r['edition'],r['line'],r['raw_sha256'])
   for i,x,dl,_ in r.get('link_slots',[]):
    k=typed(x)
    if dl in HIST and k in historical_keys:edge(k,s,'retained_historical_link',loc,i,x)
 for q,ch,l,w,proof in base.execute('select query,channel,language,form,proof from search_seed order by query,channel,language,form,proof'):
  if l in LANG and ch=='reviewed_national_form_query':seed(q,key(l,w),[ch,proof])
 d=sqlite3.connect(target);d.executescript('''pragma foreign_keys=ON;
 create table node(id integer primary key,language text,word text,unique(language,word));
 create table edge(id integer primary key,source integer references node(id),target integer references node(id),kind text,edition text,line integer,raw_sha256 text,slot integer,raw text);
 create table seed(query text,node integer references node(id),proof text,primary key(query,node)) without rowid;
 create table witness(query text,node integer references node(id),predecessor integer references node(id),edge integer references edge(id),depth integer,primary key(query,node)) without rowid;
 create table delta(query text,language text,word text,node integer references node(id),status text check(status='candidate_only'),primary key(query,language,word)) without rowid;''')
 d.executemany('insert into node values(?,?,?)',((i,*n) for i,n in enumerate(nodeids)));d.executemany('insert into edge values(?,?,?,?,?,?,?,?,?)',edges)
 for q in sorted(seeds):
  d.executemany('insert into seed values(?,?,?)',((q,n,ref) for n,ref in sorted(seeds[q].items())))
  reached=closure(adj,seeds[q]);d.executemany('insert into witness values(?,?,?,?,?)',((q,n,*v) for n,v in sorted(reached.items())))
  for n,(_,_,depth) in sorted(reached.items()):
   l,w=nodeids[n]
   if l in LANG and depth and not base.execute('select 1 from proposal where query=? and language=? and word=?',(q,l,w)).fetchone():d.execute('insert into delta values(?,?,?,?,?)',(q,l,w,n,'candidate_only'))
 d.commit();assert d.execute('pragma integrity_check').fetchone()==('ok',);assert not d.execute('pragma foreign_key_check').fetchall()
 assert not d.execute('''select 1 from witness w left join witness p on p.query=w.query and p.node=w.predecessor left join edge e on e.id=w.edge where w.depth>0 and (p.depth is null or p.depth+1<>w.depth or e.source<>w.predecessor or e.target<>w.node) limit 1''').fetchone()
 assert not d.execute('select 1 from witness w left join seed s using(query,node) where w.depth=0 and s.node is null limit 1').fetchone()
 result=dict(schema='stage64-directed-chain-overlay/1',pins=pins,counts=dict(counts),nodes=len(nodeids),edges=len(edges),seed_queries=len(seeds),witnesses=d.execute('select count(*) from witness').fetchone()[0],new_candidate_pairs=d.execute('select count(*) from delta').fetchone()[0],max_depth=d.execute('select max(depth) from witness').fetchone()[0],delta_languages=dict(d.execute('select language,count(*) from delta group by language')),new_memberships=0,production_changed=False,integrity=True,seconds=time.monotonic()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 d.close();base.close();result['overlay_sha256']=sha(target);(out/'receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
