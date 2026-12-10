"""Preserve original rosters and compile disjoint independently reviewed exact scopes."""
import argparse,gzip,hashlib,json
from pathlib import Path
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(dp,ep):
 de=json.loads(gzip.decompress(dp.read_bytes()));en=json.loads(gzip.decompress(ep.read_bytes()))
 assert en['DB_writes']==0 and en['global_certified'] is False
 out=[]
 for r in de:
  if not r['proved_exact_recorded_pool']:continue
  t=r['rank_table']
  old=r['predecessor'] if 'predecessor' in r else {'stage643:model:form:de:latin-pivot:informatio':'stage643:model:form:de:prefix:direction:in','stage643:model:ag:de:prefix:back:re:postroot:action:tion':'stage643:model:ag:de:prefix:back:re','stage643:model:da:de:latin-pivot:traditio':'stage643:model:da:de:prefix:across:trans'}[r['model']]
  ar=[['stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',[r['owner_revision'],old],r['owner_history_sha256']]]
  ar+=[[k,'rank_table=? AND model=?',[t,old],h] for k,h in sorted(r['archive_pins'].items())]
  ar+=[['stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',[r['owner_revision'],scope],edge['route_sha256']] for scope,edge in sorted(r['routes'].items())]
  ar+=[['stage643_v181_reconciled_census','id=?',[v[1]],v[2]] for v in r['census']]
  out.append({**r,'archive_locks':ar,'basis':'world-worst bound of all named and anonymous recorded prior edges plus exact owner routes'})
 for m in en['models']:
  if m['status']!='restore_scoped_recorded_only':continue
  old=m['predecessor'];f=m['F_lower']
  if 'positive_exact_first_event_contrasts' in m:
   excluded=m['positive_exact_first_event_contrasts']
   closed={v[1] for v in m['all_exact_archive_edges'] if v[-1]>=f}
   assert closed==set(excluded) and all(x['original_admission_preserved'] and len(x['frozen_POS_head_slots'])==1 for x in excluded.values())
   maxf=max((v[-1] for v in m['all_exact_archive_edges'] if v[1] not in closed),default=0)
  else:
   excluded={};maxf=m['maximum_archived_effective_F']
   assert maxf==max(x[-1] for x in m['all_exact_archive_edges'])
  assert maxf<f
  for r in m['projection_rows']:
   t=r['rank_table']
   ar=[[k,'rank_table=? AND model=?',[t,old],h[t]] for k,h in sorted(m['archived_layers'].items())]
   for event in m['events']:
    rev=event['revision']; h=event['payload_sha256']
    ar.append(['stage643_owner_postroot_batch_model_split','legacy_model=?',[old],h] if rev is None else ['stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',[rev,old],h])
   ar+=[['stage643_v181_reconciled_census','id=?',[e['census_id']],e['census_sha256']] for e in excluded.values()]
   out.append(dict(rank_table=t,model=r['model'],winner=r['representative'],F=[f,f],live_rank_sha256=r['rank_sha256'],live_q_sha256=r['pool_sha256'],
    live_edges=r['recorded_competitors_unchanged'],maximum_possible_F=maxf,recorded_only=True,coverage_complete=False,global_certified=False,archive_locks=ar,
    old_comparison_roster=m['all_exact_archive_edges'],positive_exact_first_event_contrasts=excluded,prior_owner_history=m['events']))
 assert len(out)==10
 return dict(records=sorted(out,key=lambda a:(a['rank_table'],a['model'])),input_proofs_sha256={'en_gzip':H(ep),'de_gzip':H(dp)},global_certified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('de','en'):p.add_argument(k,type=Path)
 a=p.parse_args();print(J(run(a.de,a.en)))
