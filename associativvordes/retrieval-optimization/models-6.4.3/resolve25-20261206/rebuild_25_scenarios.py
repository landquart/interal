#!/usr/bin/env python3
"""Local F-only alternatives; never certify a rank across historical branches."""
import argparse,collections,itertools,json
from pathlib import Path
from resolve_25 import read,write,sha,ro
# Explicit identity of documented working routes and their prior scenario labels.
ALIASES={
 'counterfactual:es:simil:prefix:direction:ad':'stage643:model:simil:es:prefix:direction:ad',
 'counterfactual:es:dent:native-denominal-verb:-ar':'stage643:model:dent:es:native-denominal-verb:-ar',
 'scenario:dic:it:latin-pivot:diko-aye':'stage643:model:dic:it:latin-pivot:diko-aye',
 'counterfactual:fr:inter:latin-pivot:interpres':'stage643:model:inter:fr:latin-pivot:interpres',
 'counterfactual:fr:grat:latin-pivot:gratitudo':'stage643:model:grat:fr:latin-pivot:gratitudo',
}
def run(out):
 c=ro(out/'increment/index.sqlite');freq={i:[l,h] for i,l,h in c.execute('select id,F_lower,F_upper from ipm_lexeme')};supports=collections.defaultdict(set)
 for m,l,s in c.execute('select b.model_id,m.lexeme_id,m.id from binding b join membership m on b.membership_id=m.id'):supports[m,l].add(s)
 c.close(); models={r['model']:{v['lexeme']:v['F'] for v in r['documented_candidates']} for r in read(out/'F-only-representatives.jsonl.gz')}
 groups=collections.defaultdict(list)
 for r in read(out/'resolution-ledger.jsonl.gz'):
  x=r['current'];opts=[ALIASES.get(m,m) for m in x['retained_model_choices']];p=x['preferred_model']
  if p is not None and p not in opts:opts.append(p)
  if not opts or x['status']=='documented_heritage_disagreement':continue
  groups[x['correlated_group'] or x['scope']].append((r,x,list(dict.fromkeys(opts))))
 rows=[]
 for key,ds in sorted(groups.items()):
  n=len(ds[0][2]);assert all(len(opts)==n for _,_,opts in ds),key
  scopes={x['scope'] for _,x,_ in ds}; affected={m for _,x,opts in ds for m in opts+[x['preferred_model']] if m is not None}
  for j in range(n):
   cs={m:dict(models.get(m,{})) for m in affected};assign=[]
   # Remove only candidates supplied exclusively by exact switched bindings.
   for r,x,_ in ds:
    m=x['preferred_model'];l=x['lexeme'];
    if r['binding_applied'] and m in cs and supports[m,l] and supports[m,l]<=scopes:cs[m].pop(l,None)
   for r,x,opts in ds:
    m=opts[j];assign.append({'scope':x['scope'],'model':m})
    if m is not None:cs[m][x['lexeme']]=freq[x['lexeme']]
   a=[]
   for m,cands in sorted(cs.items()):
    floor=max((v[0] for v in cands.values()),default=0);p=sorted(i for i,v in cands.items() if v[1]>=floor);a.append({'model':m,'possible_representatives':p,'unique_documented_representative':p[0] if len(p)==1 else None,'F':[floor,max((v[1] for v in cands.values()),default=0)],'candidate_count':len(cands)})
   rows.append({'group':key,'branch':j,'assignments':assign,'models':a,'preferred':all(x['preferred_model']==opts[j] and x['preferred_model'] is not None for _,x,opts in ds),'conditional_only':True,'not_global_rank_certificate':True})
 write(out/'F-only-resolution-scenarios.jsonl.gz',rows)
 p=out/'receipt.json';r=json.loads(p.read_text());r.update(resolution_scenario_sha256=sha(out/'F-only-resolution-scenarios.jsonl.gz'),resolution_scenarios=len(rows),resolution_scenario_groups=len(groups));p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);run(p.parse_args().out)
