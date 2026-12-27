"""Frozen R75 140 diagnostics + a NEW blind pool. Report source-specific and combined exact-scope/attested-national-word recall."""
import sqlite3,json,gzip,pathlib,sys,collections,unicodedata
def eval_v2(db,pool):
 c=sqlite3.connect(db);raw=json.loads(gzip.decompress(pathlib.Path(pool).read_bytes()));w=collections.defaultdict(set);g=collections.defaultdict(set);prev={}
 for f,l,word in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):w[l,unicodedata.normalize('NFC',word).lower()].add(f)
 for f,t,p in c.execute('select family,gold_targets,witness_strict from candidate_selector_reference_holdout'):g[f]=set(json.loads(t));prev[f]=p is not None
 m={};allw=set();subjects=set();anyscope={}
 for oid,l,s,gl,targets,ev in raw['retained_priority']:
  subjects.update(targets);tset=set(targets)
  for cl,word,i,path in ev:
   for fid in w.get((cl,unicodedata.normalize('NFC',word).lower()),()):
    allw.add(fid);ts=g[fid]&tset
    if ts and fid not in m:m[fid]=[min(ts),oid,l,s,gl,cl,word,i,path]
 return m,allw,subjects,prev
if __name__=='__main__':
 m,a,s,p=eval_v2(*sys.argv[1:]);print('v2',len(m),'anyword',len(a),'combined',len(set(m)|{f for f,v in p.items() if v}),'increment',len([f for f in m if not p[f]]));print([(f.split(':')[-1],q[:7]) for f,q in m.items() if not p[f]][:15])
