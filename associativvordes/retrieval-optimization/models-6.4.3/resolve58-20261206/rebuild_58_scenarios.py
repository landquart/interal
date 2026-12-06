#!/usr/bin/env python3
"""Recompute local F-only scenarios without treating protected/conditional models as bindings."""
import argparse,collections,sqlite3,json
from pathlib import Path
from resolve_58 import read,write,sha,ro

def run(out):
 c=ro(out/'increment/index.sqlite');freq={i:[l,h] for i,l,h in c.execute('select id,F_lower,F_upper from ipm_lexeme')};c.close()
 models={r['model']:{v['lexeme']:v['F'] for v in r['documented_candidates']} for r in read(out/'F-only-representatives.jsonl.gz')}
 groups=collections.defaultdict(list)
 for r in read(out/'model-review.jsonl.gz'):
  if r['model_choices'] and r['status']!='documented_binding_applied':groups[r['correlated_group'] or r['scope']].append(r)
 rows=[]
 for key,ds in sorted(groups.items()):
  n=len(ds[0]['model_choices']);assert all(len(x['model_choices'])==n for x in ds)
  for j in range(n):
   cs={m:dict(models.get(m,{})) for x in ds for m in x['model_choices'] if m is not None};assign=[]
   for x in ds:
    m=x['model_choices'][j];assign.append({'scope':x['scope'],'model':m})
    if m is not None:cs[m][x['lexeme']]=freq[x['lexeme']]
   a=[]
   for m,c in sorted(cs.items()):
    floor=max((v[0] for v in c.values()),default=0);p=sorted(i for i,v in c.items() if v[1]>=floor);a.append({'model':m,'possible_representatives':p,'unique_documented_representative':p[0] if len(p)==1 else None,'F':[floor,max((v[1] for v in c.values()),default=0)],'candidate_count':len(c)})
   rows.append({'group':key,'branch':j,'assignments':assign,'models':a,'preferred':all(x['preferred_model']==x['model_choices'][j] and x['preferred_model'] is not None for x in ds),'conditional_only':True})
 write(out/'F-only-scenarios.jsonl.gz',rows)
 p=out/'receipt.json';r=json.loads(p.read_text());r.update(scenario_sha256=sha(out/'F-only-scenarios.jsonl.gz'),scenarios=len(rows),scenario_groups=len(groups));p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);run(p.parse_args().out)
