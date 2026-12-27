"""Read-only comparison of both frozen discovery packets. No changes to the generation or classification."""
import collections,sqlite3,gzip,json,sys,unicodedata,pathlib,hashlib
def run(db,old,new,ext):
 c=sqlite3.connect(db);W=collections.defaultdict(set);G={f:set(json.loads(t)) for f,t in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};ex=json.loads(pathlib.Path(ext).read_text());baseline={f for f,v in G.items() if v}
 for f,root,m,t,refs,ds in ex:assert not G[f];G[f].add(t)
 for f,l,w in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):W[l,unicodedata.normalize('NFC',w).lower()].add(f)
 out={};gen=set()
 def check(ts,ev,kind,oid):
  gen.update(ts)
  for l,w in ev:
   for f in W[l,unicodedata.normalize('NFC',w).lower()]:
    shared=G[f]&ts
    if shared:out.setdefault(f,[min(shared),l,w,kind,oid])
 legacy=json.load(gzip.open(old));gloss=json.load(gzip.open(new))
 for t,oid,lg,w,ev in legacy['named']:check({t},ev,'lexical',oid)
 for t,ss,w,tg,ci,pi in legacy['reverse']:check({t},[('en',w)],'reverse',[ss,ci,pi])
 for oid,lg,term,gl,ts,ev in gloss['retained_priority']:check(set(ts),[(l,w) for l,w,*_ in ev],'gloss',oid)
 assert len(baseline&out.keys())==35
 return dict(reference=len(G),coded=sum(bool(v) for v in G.values()),original_strict=len(baseline&out.keys()),combined_strict=len(out),newly_coded_strict=sorted(set(out)-baseline),gold_target_observed_without_member_filter=sum(bool(gen&g) for g in G.values()),witnesses=out)
if __name__=='__main__':
 result=run(*sys.argv[1:5]);pathlib.Path(sys.argv[5]).write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in result.items() if k!='witnesses'})
