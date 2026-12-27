"""New-only target senses; deterministic proposals for EARLIER type using one actually attested comparison spelling, never a proof of semantics or family acceptance."""
import json,gzip,sys,pathlib,sqlite3,collections,time
from screen_missing_national_equivalents import norm,ok
from r22_bound_dictionary import load_lexical
c=sqlite3.connect(sys.argv[1]);T={x[0] for x in c.execute("select target from selection_alt_scope_queue where earlier_scope='outside_prior_union'")};out={};s=time.monotonic();_,_,W=load_lexical();groups=collections.defaultdict(lambda:collections.defaultdict(set))
for l,mp in W.items():
 for (w,p),ts in mp.items():
  if not w.isalpha():continue
  for t in T&ts:groups[t][l].add(w)
for t,L in groups.items():
 if len(L)<5:continue
 forms=set.union(*L.values());best=None
 for a in sorted(forms):
  hits={l:min((w for w in ws if ok(norm(a),norm(w))),default=None) for l,ws in sorted(L.items())};hits={l:w for l,w in hits.items() if w}
  if len(hits)>=5 and (not best or len(hits)>len(best[1])):best=[a,hits]
 if best:out[t]=best
pathlib.Path('r82-alt-earlier-type.private.gz').write_bytes(gzip.compress(json.dumps(out,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
print('original_queue',len(T),'scoped_lexical_tables',len(groups),'five-control_proposals',len(out),'elapsed',round(time.monotonic()-s,3),flush=True)
