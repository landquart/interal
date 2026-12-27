"""Measure reference scope coverage AFTER both blind packets are sealed. Candidate meanings and eligible primary N/V parts are separate logical concepts."""
import sqlite3,pathlib,sys,json,shutil,gzip,hashlib,collections,unicodedata
from prepare_shared_candidate_inputs import key
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
src,dst,ref,p1,p2=sys.argv[1:];assert sha(src)=='b711f1c941a4c30833307cb19e740893d08a639d67703b98b7139b6ac4de78cd' and not pathlib.Path(dst).exists()
assert sha(p1)=='0534fcedcf13b3400030962d59f1d78908fb23ffdf4ad6376b6a73958712d5f3' and sha(p2)=='4a10fb10224c321fc7fe8937c9473fb1313b33b12fd2823af5b32af52848701a'
a=json.load(gzip.open(p1));b=json.load(gzip.open(p2))['retained_priority'];shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table selection_adj_direct(target text,target_slot int,source text,source_slot int,child_key text,primary key(target,target_slot,source,source_slot)) without rowid;
 create table selection_adj_named(target text,origin_id int,primary key(target,origin_id)) without rowid;
 create table selection_adj_target_check(target text primary key,work text) without rowid;
 create table selection_124_control(family text primary key,gold_targets text,only_adjective int,prior_baseline_hit int,exact_direct_hit text,named_gloss_hit text) without rowid;""")
words=collections.defaultdict(set)
for f,l,w in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):words[l,unicodedata.normalize('NFC',w).lower()].add(f)
gold={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')}
for file in ('r79-frozen-holdout-extension.json','r89-frozen-20.json'):
 for f,r,m,t,*_ in json.load(open(file)):assert not gold[f];gold[f].add(t)
found=[{},{}];scopes=set()
for t,ti,s,si,tw,sw in a:
 assert t.endswith('-a');scopes.add(t);c.execute('insert into selection_adj_direct values(?,?,?,?,?)',(t,ti,s,si,key('en',sw)))
 for f in words['en',sw.lower()]:
  if t in gold[f]:found[0].setdefault(f,[t,ti,s,si])
for i,l,w,g,ts,ns in b:
 for t in ts:
  assert t.endswith('-a');c.execute('insert into selection_adj_named values(?,?)',(t,i));scopes.add(t)
 for nl,nw,k,path in ns:
  for f in words[nl,nw.lower()]:
   z=set(ts)&gold[f]
   if z:found[1].setdefault(f,[min(z),i,nl,k,path])
for t in sorted(scopes):c.execute('insert into selection_adj_target_check values(?,?)',(t,'check_scope_and_boundary; establish equivalent N/V per methodology; never count an adjective directly as primary or declare automatic nonfull'))
base=json.load(open('r89-baseline-extended.json'))['witnesses']
for f,ts in gold.items():c.execute('insert into selection_124_control values(?,?,?,?,?,?)',(f,json.dumps(sorted(ts)),int(bool(ts) and all(t.endswith('-a') for t in ts)),int(f in base),json.dumps(found[0][f]) if f in found[0] else None,json.dumps(found[1][f]) if f in found[1] else None))
assert len(base)==53 and len(found[0])==0 and set(found[1])=={'et11:family:sol'} and sum(bool(v) for v in gold.values())==124
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print(len(scopes),sha(dst))
