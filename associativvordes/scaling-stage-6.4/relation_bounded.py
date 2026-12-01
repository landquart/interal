#!/usr/bin/env python3
"""Reconstruct EtymDB multi-parent relation context and directional paths.
A source path is not a normative membership, canonical identity or model.
All proposal edges are retained, including cognate comparisons.
"""
import collections, hashlib, json, sqlite3, sys, time, resource, os
from pathlib import Path
PINS={'index':'ac8d5471abca6c639a27e03ea9fe4724ae713c90cb13782a2dff28a8e2b10964','etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10'}
DIRECTION={'inh','bor','der','der(p)','der(s)','cmpd+bor','cmpd'}
DOC='https://github.com/clefourrier/EtymDB/blob/878e5a55627048c6ed414a7b23739fe2385bd723/'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def parse(raw):return raw.rstrip(b'\r\n').decode('utf-8').split('\t')
def reach(a,edges,mode):
 # Reachability does not assert identity, semantic continuity or model.
 # No depth limit; cycle-safe, stable shortest witness only. Every edge is retained elsewhere.
 seen={a:None};queue=collections.deque([a])
 while queue:
  x=queue.popleft()
  for line,c,kind,g in edges.get(x,()):
   if mode!='proposal' and kind not in DIRECTION:continue
   if mode=='unary' and g.startswith('-'):continue
   if c not in seen:seen[c]=(x,line);queue.append(c)
 return seen
def path(a,b,seen):
 p=[]
 while b!=a:
  x,line=seen[b];p.append([x,line,b]);b=x
 return p[::-1]
def run(index,root,out):
 t=time.monotonic();out.mkdir(exist_ok=True,parents=True)
 for k,p in [('index',index),*((k,root/k) for k in PINS if k!='index')]:check(sha(p)==PINS[k],'pin '+k)
 d=sqlite3.connect(f'file:{index}?mode=ro',uri=True);dbpath=out/'relation-context.sqlite';part=out/'relation-context.partial.sqlite';receipt=out/'report.json'
 check(not dbpath.exists() and not part.exists(),'use fresh output directory')
 e=sqlite3.connect(part);e.execute('pragma foreign_keys=on');e.executescript('''create table native_value(id text primary key,line integer unique,language text,source_discriminator text,form text,gloss text,raw_sha256 text,raw blob);create table parent_group(id text primary key,line integer unique,raw_sha256 text,raw blob);create table group_slot(group_id text references parent_group(id),slot integer,parent text references native_value(id),primary key(group_id,slot)) without rowid;create table relation(line integer primary key,kind text,child text references native_value(id),source_parent text,direction_status text,raw_sha256 text,raw blob);create table relation_parent(line integer references relation(line),slot integer,parent text references native_value(id),primary key(line,slot)) without rowid;create table anchor_relation(anchor text,line integer references relation(line),parent text references native_value(id),primary key(anchor,line,parent)) without rowid;create table candidate_path(anchor text,native_id text references native_value(id),language text,route_status text,directed_possible integer,unary_possible integer,witness text,membership text,model_id text,primary key(anchor,native_id)) without rowid;create table meta(key text primary key,value text);''')
 def edges():return d.execute('select anchor,line,parent,child,kind,raw_parent from native_evidence order by anchor,line,parent')
 lines={r[1] for r in edges()};gids={r[5] for r in edges() if r[5].startswith('-')};groups={};group_raw={}
 with (root/'etymdb_links_index.csv').open('rb') as f:
  for n,b in enumerate(f,1):
   g,*parents=parse(b)
   if g in gids:check(g not in groups and parents,'parent group');groups[g]=parents;group_raw[g]=(n,b)
 check(set(groups)==gids,'missing group')
 source_rel={};wanted={r[2] for r in edges()}|{r[3] for r in edges()}|{r[0] for r in edges()}|{p for g in groups.values() for p in g}
 wanted.update(x[0] for x in d.execute('select native_id from native_candidate union select anchor from native_completed'))
 with (root/'etymdb_links_info.csv').open('rb') as f:
  for n,b in enumerate(f,1):
   if n in lines:
    kind,c,g=parse(b);check(kind in DIRECTION|{'cog'},'unknown type');source_rel[n]=(kind,c,g,b)
 check(set(source_rel)==lines,'relation source rows')
 with e,(root/'etymdb_values.csv').open('rb') as f:
  for n,b in enumerate(f,1):
   x=parse(b);i,l,s,w,*g=x
   if i in wanted:e.execute('insert into native_value values (?,?,?,?,?,?,?,?)',(i,n,l,s,w,'\t'.join(g),hashlib.sha256(b).hexdigest(),b))
  check(e.execute('select count(*) from native_value').fetchone()[0]==len(wanted),'all endpoints including group co-parents')
  for g in sorted(groups):
   n,b=group_raw[g];e.execute('insert into parent_group values (?,?,?,?)',(g,n,hashlib.sha256(b).hexdigest(),b));e.executemany('insert into group_slot values (?,?,?)',((g,i,p) for i,p in enumerate(groups[g])))
  for n,(k,c,g,b) in sorted(source_rel.items()):
   e.execute('insert into relation values (?,?,?,?,?,?,?)',(n,k,c,g,'comparison_not_direction' if k=='cog' else 'source_asserted_direction_requires_review',hashlib.sha256(b).hexdigest(),b));e.executemany('insert into relation_parent values (?,?,?)',((n,i,p) for i,p in enumerate(groups.get(g,[g]))))
  for a,n,p,c,k,g in edges():
   x=source_rel[n];check((k,c,g)==x[:3] and p in groups.get(g,[g]),'expanded row disagrees with original group');e.execute('insert into anchor_relation values (?,?,?)',(a,n,p))
  # Validate original values in one streaming pass.
  for a,n,l,w,g,ln in d.execute('select * from native_candidate order by anchor,native_id'):
   x=e.execute('select language,form,gloss,line from native_value where id=?',(n,)).fetchone();check(x==(l,w,g,ln),'candidate original value')
  bylang=collections.defaultdict(collections.Counter);totals=collections.Counter();rpaths=collections.Counter()
  for a, in d.execute('select anchor from native_completed order by anchor'):
   adj=collections.defaultdict(list)
   for n,p,c,k,g in d.execute('select line,parent,child,kind,raw_parent from native_evidence where anchor=? order by line,parent',(a,)):adj[p].append((n,c,k,g))
   paths={k:reach(a,adj,k) for k in ('proposal','directed','unary')}
   for b,l in d.execute('select native_id,language from native_candidate where anchor=? order by native_id',(a,)):
    check(b in paths['proposal'],'retrieval path missing')
    status='self_anchor' if a==b else 'source_direction_unary_path' if b in paths['unary'] else 'source_direction_group_context' if b in paths['directed'] else 'comparison_only_reachability'
    mode='unary' if b in paths['unary'] else 'directed' if b in paths['directed'] else 'proposal'
    witness=path(a,b,paths[mode]);e.execute('insert into candidate_path values (?,?,?,?,?,?,?,?,?)',(a,b,l,status,int(b in paths['directed']),int(b in paths['unary']),canon(witness),'not_assessed',None));bylang[l][status]+=1;totals[status]+=1;rpaths[status]+=len(witness)
  e.executemany('insert into meta values (?,?)',[('input_pins',canon(PINS)),('upstream_readme',DOC+'README.md'),('upstream_relation_extractor',DOC+'extraction_scripts/etymology_analyser.pl'),('scope','source relations only; not normative proof'),('code_sha256',sha(Path(__file__)))])
 # Exact projection of all original expanded edges (no loss) and candidates.
 e.execute('attach database ? as prior',(f'file:{index}?mode=ro',));q='select a.anchor,a.line,a.parent,r.child,r.kind,r.source_parent from anchor_relation a join relation r using(line)'
 for left,right in [(q,'select * from prior.native_evidence'),('select anchor,native_id,language from candidate_path','select anchor,native_id,language from prior.native_candidate')]:
  check(not e.execute(f'select 1 from ({left} except {right}) limit 1').fetchone() and not e.execute(f'select 1 from ({right} except {left}) limit 1').fetchone(),'loss or change')
 check(e.execute('pragma integrity_check').fetchall()==[('ok',)] and not e.execute('pragma foreign_key_check').fetchall(),'integrity')
 # Controls: cognacy is not directional; group membership not unary; cycles terminate.
 fixture={'a':[(1,'b','cog','a'),(2,'c','der(s)','-1')],'c':[(3,'a','bor','c'),(4,'d','inh','c')]}
 check(set(reach('a',fixture,'proposal'))=={'a','b','c','d'},'proposal control');check(set(reach('a',fixture,'directed'))=={'a','c','d'},'cognacy control');check(set(reach('a',fixture,'unary'))=={'a'},'group control')
 co_parents=e.execute('select count(*) from (select distinct parent from group_slot except select distinct parent from anchor_relation)').fetchone()[0]
 counts={k:e.execute('select count(*) from '+k).fetchone()[0] for k in ('native_value','parent_group','group_slot','relation','relation_parent','anchor_relation','candidate_path')}
 by_kind=dict(e.execute('select kind,count(*) from relation group by kind'))
 e.close();d.close();os.replace(part,dbpath)
 r={'schema':'stage64-relation-context/1','pins':PINS,'upstream':[DOC+'README.md',DOC+'extraction_scripts/etymology_analyser.pl'],'counts':counts,'relations_by_kind':by_kind,'co_parents_not_in_prior_expanded_parent_set':co_parents,'candidate_route_status':dict(totals),'by_language':{k:dict(v) for k,v in sorted(bylang.items())},'witness_steps':dict(rpaths),'all_prior_edges_and_candidates_preserved':True,'direction_and_group_controls':3,'foreign_key_errors':0,'scientific_acceptance':False,'new_memberships':0,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'database_sha256':sha(dbpath),'database_bytes':dbpath.stat().st_size}
 receipt.write_text(canon(r)+'\n');print(canon(r),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:4]))
