#!/usr/bin/env python3
"""All first explicit source formation events, no cutoff. Not canonical models.
Borrowing/inheritance transport only when the source relation has one parent.
Compound borrowing, unexplained derivation and ambiguous source groups stay unresolved.
Cognate links are never treated as directed proof.
"""
import collections, hashlib, json, os, resource, sqlite3, sys, time
from pathlib import Path
PIN='07cfb3493e00cd9aca758b1c68dd25484b6ab2ab864152cb765f6d693d4afa6c'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def transport(edge):
 return edge[3] in ('inh','bor') and not edge[4].startswith('-')
def directed(edge):return edge[3] in ('inh','bor','der','der(p)','der(s)','cmpd','cmpd+bor')
def flood(start,adj,allow):
 seen={start};q=collections.deque([start])
 while q:
  x=q.popleft()
  for edge in adj.get(x,()):
   if allow(edge) and edge[2] not in seen:seen.add(edge[2]);q.append(edge[2])
 return seen
def frontier(anchor,adj):
 zero=flood(anchor,adj,transport);events={};hits=collections.defaultdict(set)
 for x in sorted(zero):
  for edge in adj.get(x,()):
   if directed(edge) and not transport(edge):
    k=(edge[0],edge[1]);check(k not in events,'duplicate first source event');events[k]=edge
    for y in flood(edge[2],adj,directed):hits[y].add(k)
 return zero,events,hits
def oracle(anchor,adj):
 # Independent product-state traversal, including cycles and all alternative first events.
 seen={(anchor,None)};q=collections.deque(seen)
 while q:
  x,event=q.popleft()
  for edge in adj.get(x,()):
   if not directed(edge):continue
   e=event if event is not None or transport(edge) else (edge[0],edge[1])
   state=(edge[2],e)
   if state not in seen:seen.add(state);q.append(state)
 zero={n for n,e in seen if e is None};hits=collections.defaultdict(set)
 for n,e in seen:
  if e is not None:hits[n].add(e)
 return zero,hits
def formation(edge,parents):
 line,base,child,kind,group=edge
 vals=[(i,p,w,l) for i,p,w,l in parents[line]]
 slots=[i for i,p,w,l in vals if p==base]
 check(slots,'base not in original group')
 # These are source-observed component positions. A hyphen marker is not a new normative allomorph.
 aff=[]
 if kind=='der(s)' and len(vals)>1 and vals[-1][2].startswith('-') and not vals[-1][2].endswith('-'):
  if len(slots)==1 and slots[0]!=vals[-1][0]:aff=[vals[-1]]
 elif kind=='der(p)' and len(vals)>1 and vals[0][2].endswith('-') and not vals[0][2].startswith('-'):
  if len(slots)==1 and slots[0]!=vals[0][0]:aff=[vals[0]]
 status='source_explicit_suffix_slot' if aff and kind=='der(s)' else 'source_explicit_prefix_slot' if aff else 'source_formation_requires_analysis'
 return status,slots,aff,vals

def run(source,out):
 t=time.monotonic();check(sha(source)==PIN,'source pin');out.mkdir(exist_ok=True,parents=True);target=out/'formation-frontier.sqlite';part=out/'formation-frontier.partial.sqlite';check(not target.exists() and not part.exists(),'fresh build required')
 s=sqlite3.connect(f'file:{source}?mode=ro',uri=True);d=sqlite3.connect(part);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
 d.executescript('''create table event(anchor text,line integer,parent text,child text,kind text,source_parent text,component_status text,base_slots text,affix_slots text,all_parent_slots text,primary key(anchor,line,parent)) without rowid;create table candidate(anchor text,native_id text,language text,route_status text,transport_only_possible integer,first_event_count integer,explicit_slot_event_count integer,source_model_status text,canonical_model_id text,primary key(anchor,native_id)) without rowid;create table candidate_event(anchor text,native_id text,line integer,parent text,primary key(anchor,native_id,line,parent),foreign key(anchor,native_id) references candidate(anchor,native_id),foreign key(anchor,line,parent) references event(anchor,line,parent)) without rowid;create table meta(key text primary key,value text);''')
 parents=collections.defaultdict(list)
 for line,slot,p,w,l in s.execute('select r.line,r.slot,r.parent,n.form,n.language from relation_parent r join native_value n on n.id=r.parent order by r.line,r.slot'):parents[line].append((slot,p,w,l))
 counts=collections.Counter();bylang=collections.defaultdict(collections.Counter);evt_counts=collections.Counter();n_oracle=0
 # Verify graph semantics on counterexample, including a cycle, a comparison and two alternative events.
 fixture={'a':[(1,'a','b','inh','a'),(2,'a','c','der(s)','-1'),(3,'a','q','cog','a')],'b':[(4,'b','c','der(p)','-2')],'c':[(5,'c','b','bor','c')]}
 zz,ee,hh=frontier('a',fixture);oz,oh=oracle('a',fixture);check(zz==oz=={'a','b'} and hh==oh and hh['c']=={(2,'a'),(4,'b')} and 'q' not in hh,'cycle and alternative control')
 with d:
  d.executemany('insert into meta values (?,?)',[('source_sha256',PIN),('code_sha256',sha(Path(__file__))),('scope','first explicit source formation event, no canonical model assignment')])
  for a, in s.execute("select distinct anchor from candidate_path order by anchor"):
   adj=collections.defaultdict(list)
   for line,p,c,k,g in s.execute("select a.line,a.parent,r.child,r.kind,r.source_parent from anchor_relation a join relation r using(line) where a.anchor=? order by a.line,a.parent",(a,)):adj[p].append((line,p,c,k,g))
   z,events,hits=frontier(a,adj);oz,oh=oracle(a,adj);check(z==oz and hits==oh,'oracle mismatch '+a);n_oracle+=1
   statuses={}
   for k,e in sorted(events.items()):
    status,slots,aff,vals=formation(e,parents);statuses[k]=status;evt_counts[status]+=1;d.execute('insert into event values (?,?,?,?,?,?,?,?,?,?)',(a,*e,status,canon(slots),canon(aff),canon(vals)))
   for n,l,route,direct in s.execute("select native_id,language,route_status,directed_possible from candidate_path where anchor=? order by native_id",(a,)):
    h=sorted(hits.get(n,set()));zero=n in z;check(bool(h or zero)==bool(direct),'direction coverage '+a+':'+n)
    explicit=sum(statuses[k]!='source_formation_requires_analysis' for k in h)
    status='no_directed_path' if not direct else 'source_anchor' if n==a else 'competing_first_events_or_transport' if len(h)>1 or (zero and h) else 'single_explicit_source_slot' if explicit==1 else 'single_unresolved_source_event' if h else 'no_formation_event_documented'
    d.execute('insert into candidate values (?,?,?,?,?,?,?,?,?)',(a,n,l,route,int(zero),len(h),explicit,status,None));d.executemany('insert into candidate_event values (?,?,?,?)',((a,n,*k) for k in h));counts[status]+=1;bylang[l][status]+=1
 check(sum(counts.values())==s.execute('select count(*) from candidate_path').fetchone()[0] and n_oracle==s.execute("select count(distinct anchor) from candidate_path").fetchone()[0],'candidate count');check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');check(d.execute('select count(*) from candidate where canonical_model_id is not null').fetchone()[0]==0,'unapproved promotion')
 n_events=d.execute('select count(*) from event').fetchone()[0];n_links=d.execute('select count(*) from candidate_event').fetchone()[0];d.close();s.close();os.replace(part,target)
 r={'schema':'stage64-first-formation-frontier/1','source_sha256':PIN,'database_sha256':sha(target),'database_bytes':target.stat().st_size,'candidate_count':sum(counts.values()),'source_events':n_events,'candidate_event_links':n_links,'by_status':dict(counts),'by_language':{k:dict(v) for k,v in sorted(bylang.items())},'event_types':dict(evt_counts),'independent_algorithm_equivalence':True,'anchors_compared':n_oracle,'cycle_alternative_and_cognate_control':True,'new_canonical_models':0,'scientific_acceptance':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 (out/'report.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
