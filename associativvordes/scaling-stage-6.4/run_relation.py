from pathlib import Path
import sys,sqlite3,time,json
R=Path(__file__).parent.resolve();sys.path[:0]=[str(R/'code'/p) for p in ('scaling-stage-6.3','scaling-stage-6.2','scaling-stage-6.1')]
import relation_general as rg, formation_general as fg
from resource_native import atom,sha,need
out=R/'result';p=out/'native-projection.sqlite';native=out/'native100/native.sqlite';old=Path('/mnt/data/stage63_work');t=time.monotonic()
if not p.exists():
 with sqlite3.connect(p) as d:
  d.execute('attach database ? as src',(str(native),))
  for tab in ('candidate','evidence','completed'):d.execute('create table native_'+tab+' as select * from src.'+tab)
  for tab in ('candidate','evidence','completed'):d.execute('create index ix_'+tab+' on native_'+tab+'(anchor)')
# Avoid all-anchor adjacency maps, retain original source evidence and decision semantics.
code=Path(rg.__file__).read_text();code=code.replace("edges=d.execute('select anchor,line,parent,child,kind,raw_parent from native_evidence order by anchor,line,parent').fetchall();check(len(edges)==d.execute('select count(*) from native_evidence').fetchone()[0],'input edges')", "def edges():return d.execute('select anchor,line,parent,child,kind,raw_parent from native_evidence order by anchor,line,parent')")
code=code.replace('for r in edges}', 'for r in edges()}').replace('for r in edges if','for r in edges() if').replace('for a,n,p,c,k,g in edges:', 'for a,n,p,c,k,g in edges():')
a=code.index('  adjacency=');b=code.index('  bylang=',a)
code=code[:a]+'''  # Validate original values in one streaming pass.
  for a,n,l,w,g,ln in d.execute('select * from native_candidate order by anchor,native_id'):
   x=e.execute('select language,form,gloss,line from native_value where id=?',(n,)).fetchone();check(x==(l,w,g,ln),'candidate original value')
'''+code[b:]
code=code.replace("   paths={k:reach(a,adjacency[a],k) for k in ('proposal','directed','unary')}\n   for b,l in candidates[a]:", "   adj=collections.defaultdict(list)\n   for n,p,c,k,g in d.execute('select line,parent,child,kind,raw_parent from native_evidence where anchor=? order by line,parent',(a,)):adj[p].append((n,c,k,g))\n   paths={k:reach(a,adj,k) for k in ('proposal','directed','unary')}\n   for b,l in d.execute('select native_id,language from native_candidate where anchor=? order by native_id',(a,)):")
code=code.replace('stage63-relation-context/1','stage64-relation-context/1')
(R/'relation_bounded.py').write_text(code)
import relation_bounded as rb
rb.PINS['index']=sha(p)
if not (out/'relation/relation-context.sqlite').exists():rb.run(p,R/'sources',out/'relation')
rel=out/'relation/relation-context.sqlite'
code=Path(fg.__file__).read_text();a=code.index(' adj=collections.defaultdict');b=code.index(' counts=collections.Counter',a);code=code[:a]+code[b:]
code=code.replace('  for a in sorted(cs):\n   z,events,hits=frontier(a,adj[a]);oz,oh=oracle(a,adj[a]);','  for a, in s.execute("select distinct anchor from candidate_path order by anchor"):\n   adj=collections.defaultdict(list)\n   for line,p,c,k,g in s.execute("select a.line,a.parent,r.child,r.kind,r.source_parent from anchor_relation a join relation r using(line) where a.anchor=? order by a.line,a.parent",(a,)):adj[p].append((line,p,c,k,g))\n   z,events,hits=frontier(a,adj);oz,oh=oracle(a,adj);').replace('   for n,l,route,direct in cs[a]:','   for n,l,route,direct in s.execute("select native_id,language,route_status,directed_possible from candidate_path where anchor=? order by native_id",(a,)):').replace('n_oracle==len(cs)','n_oracle==s.execute("select count(distinct anchor) from candidate_path").fetchone()[0]').replace('stage63-first-formation-frontier/1','stage64-first-formation-frontier/1')
(R/'formation_bounded.py').write_text(code)
import formation_bounded as fb
fb.PIN=sha(rel)
if not (out/'formation/formation-frontier.sqlite').exists():fb.run(rel,out/'formation')
for nm,db,tables in [('relation','relation-context.sqlite',['anchor_relation','candidate_path']),('formation','formation-frontier.sqlite',['event','candidate','candidate_event'])]:
 with sqlite3.connect(out/nm/db) as d:
  d.execute('attach database ? as prior',(str(old/nm/db),))
  for tab in tables:need(not d.execute(f'select * from prior.{tab} except select * from main.{tab} limit 1').fetchone(),'prior projection '+tab)
atom(out/'relation-formation-receipt.json',{'prior_projection_exact':True,'relation':json.loads((out/'relation/report.json').read_text()),'formation':json.loads((out/'formation/report.json').read_text()),'seconds':time.monotonic()-t});print('RELATION_FORMATION_COMPLETE',flush=True)
