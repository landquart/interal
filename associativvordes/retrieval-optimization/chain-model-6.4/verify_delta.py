#!/usr/bin/env python3
"""Validate disjoint append-only overlays and score only the frozen development frame."""
import collections as C,gzip,json,pathlib as P,sqlite3,sys
from chain_search import sha
PINS=['dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce','f68be30b6a2e7b0cec18287702c124f020b57c7c6688d8b9d56cf3934971bc1f','ead42bff3094f77529d55c0fab820ea92cd15b7cb5b248a99fbc00c2de19a3f6']
def ro(p):return P.Path(p).resolve().as_uri()+'?mode=ro&immutable=1'
def main(base,chain,morph,frozen,out):
 assert [sha(p) for p in (base,chain,morph,frozen)]==PINS
 d=sqlite3.connect(ro(base),uri=True);d.execute('attach database ? as chain',(ro(chain),));d.execute('attach database ? as morph',(ro(morph),));d.execute('pragma query_only=ON')
 for x in ('main','chain','morph'):
  assert d.execute(f'pragma {x}.integrity_check').fetchone()==('ok',);assert not d.execute(f'pragma {x}.foreign_key_check').fetchall()
 for a,b in [('main.effective_proposal','chain.delta'),('main.effective_proposal','morph.delta'),('chain.delta','morph.delta')]:assert not d.execute(f'select 1 from {a} a join {b} b using(query,language,word) limit 1').fetchone()
 counts=C.Counter();by=C.defaultdict(C.Counter);hits=[]
 for r in map(json.loads,gzip.open(frozen,'rt')):
  if r['split']!='development' or not r['registered']:continue
  l=r['language'];counts['rows']+=1;by[l]['rows']+=1
  if r['retrieved']:counts['old_hits']+=1;by[l]['old_hits']+=1;continue
  k=(r['query'],l,r['word']);v=d.execute('select 1 from chain.delta where query=? and language=? and word=?',k).fetchone();w=d.execute('select stem,source,line,raw_sha256 from morph.delta where query=? and language=? and word=?',k).fetchone()
  status='chain' if v else 'glemm' if w else 'remaining';counts[status]+=1;by[l][status]+=1
  if v or w:hits.append(dict(id=r['id'],family=r['family'],language=l,word=r['word'],channel=status,morph_source=w))
 assert counts=={'rows':7108,'old_hits':6292,'remaining':800,'chain':15,'glemm':1}
 base_n=d.execute('select count(*) from effective_proposal').fetchone()[0];n1=d.execute('select count(*) from chain.delta').fetchone()[0];n2=d.execute('select count(*) from morph.delta').fetchone()[0];assert (base_n,n1,n2)==(5484693,5698,8556)
 assert d.execute("select count(*) from effective_decision where status='eligible' and working_membership=1").fetchone()[0]==91
 d.close();assert [sha(p) for p in (base,chain,morph,frozen)]==PINS
 result=dict(schema='stage64-delta-audit/1',counts=counts,by_language=by,diagnostic_hits=hits,base_candidate_pairs=base_n,new_chain_pairs=n1,new_glemm_pairs=n2,union_candidate_pairs=base_n+n1+n2,development_coverage=(6292+15+1)/7108,base_unchanged=True,integrity=True,disjoint_overlays=True,validation_reopened=False,independent_test=False,stage64_complete=False,production_changed=False)
 P.Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='diagnostic_hits'},ensure_ascii=False,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
