"""Read-only comparison sensitivity for the two remaining finite conditional priorities."""
import argparse,copy,hashlib,json,sqlite3
from pathlib import Path
from reconcile import RANK,POOL,SCRIPT_SHA256,load_refresh,J,H
from apply import ro,sha,req
P=argparse.ArgumentParser()
for n in ('database','script','output'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
refresh=load_refresh(a.script,SCRIPT_SHA256)
D={'assigner\tnoun':('stage643:model:sign:en:prefix:direction:ad','Keep observed comparison in the parent model, or omit it there solely to model a separately reviewed agent model. A separate model has no established confirmed contender set.'),
   'seroconvert\tverb':('stage643:model:vert:en:prefix:together:con','Keep the existing compound comparison, or omit it solely to model unconfirmed lexical scope. This does not deny the certain positive-direction use.')}
out={}
with sqlite3.connect(ro(a.database),uri=True)as c:
 for key,(mid,note) in D.items():
  scopes={}
  for rank in RANK:
   [p]=c.execute('select payload from '+POOL+' where rank_table=? and model=?',(rank,mid)).fetchone()
   [r]=c.execute('select payload from '+rank+' where model=?',(mid,)).fetchone()
   q,v=json.loads(p),json.loads(r)
   n=[x for x in q['recorded_competitors']if x[:2]==['external',key]]
   req(len(n)==1 and v['open_external_competitors'].count(n[0][1:3])==1,'wrong priority comparison')
   q0,v0=copy.deepcopy(q),copy.deepcopy(v);q1,v1=copy.deepcopy(q),copy.deepcopy(v)
   refresh(v0,q0)
   q1['recorded_competitors'].remove(n[0]);v1['open_external_competitors'].remove(n[0][1:3]);refresh(v1,q1)
   def result(x):
    return {'strict_recorded_representative':x['strict_recorded_representative'],'documented_representative':x['documented_representative'],'status':x['status'],
            'lower_F':x['representative_F_lower'],'overlap_count':len(x['unbounded_or_overlapping_recorded_competitors']),'coverage_complete':x['coverage_complete'],'global_certified':x['global_certified']}
   scopes[rank]={'observed_exact_comparison':n[0],'rank_pool_original_sha256':H(q),'unchanged_scenario':result(q0),'hypothetical_only_omit_comparison':result(q1)}
  req(scopes[RANK[0]]['observed_exact_comparison']==scopes[RANK[1]]['observed_exact_comparison'],'rank mirror changed')
  out[key]={'model':mid,'scenario_interpretation':note,'rank_mirrors':scopes,'not_removal_or_global_proof':True,'writes':0}
a.output.write_text(json.dumps({'base_sha256':sha(a.database),'ranking_kernel_sha256':sha(a.script),'statistics':out,'no_production_or_frequency_change':True},ensure_ascii=False,sort_keys=True,indent=2)+'\n')
for k,w in out.items():
 print(k,[(t,v['unchanged_scenario']['status'],v['hypothetical_only_omit_comparison']['status'],v['unchanged_scenario']['overlap_count'],v['hypothetical_only_omit_comparison']['overlap_count'])for t,v in w['rank_mirrors'].items()])
