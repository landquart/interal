#!/usr/bin/env python3
"""Prove the checkpoint coverage and spell out what the national release does not certify."""
import argparse,collections,gzip,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en':752,'de':543,'ru':400}
C=collections.Counter
Y='strict_representative_within_documented_and_recorded_residual_pool'
def read(p):return map(json.loads,gzip.open(p,'rb'))
def run(n,stage,paths,out):
 x0=stage
 ares={}
 for lane,p in paths.items():
  w=n/f'active-handoff-v{x0}'/lane
  meta=json.loads((w/f'{lane}-receipt.json').read_text())
  require(meta['lane']==lane and meta['database_sha256']==digest(p),'handoff index preimage wrong')
  # Actual signed later model topology, not a pre-correction fixed model count.
  lineage=n/f'v{x0}-proof/{lane}-postroot-lineage-census.json'
  current=json.loads(lineage.read_text())
  require(current['lane']==lane and current['sqlite_sha256']==meta['database_sha256'] and current['all_exact_owner_routes_still_active'],'owner lineage preimage wrong')
  approved={l:d['canonical_models']for l,d in current['by_language'].items()}
  require(set(approved)==set(N) and all(approved[l]==N[l]+current['by_language'][l]['postroot_model_delta'] for l in N),
    'owner lineage model counts do not reconcile with the national baseline')
  for f in meta['outputs']:
   require(digest(w/f['file'])==f['sha256'],'immutable handoff export mismatch')
  exact=C();comp=collections.defaultdict(C);by_status=collections.defaultdict(C)
  for a in read(w/f'{lane}-exact-recorded-competition.jsonl.gz'):
   l=a['language'];c=comp[l];c['stored_comparisons']+=1
   if a['comparator_can_affect_representative']:
    c['potentially_influences_current_recorded_representative']+=1
    c['typed_external_current']+=int(a['kind']=='external' and '\t' in (a['ref']or ''))
    c['untyped_external_current']+=int(a['kind']=='external' and '\t' not in (a['ref']or ''))
    c['internal_or_archival_current']+=int(a['kind']!='external')
    if a['proof_links']:c['has_at_least_one_documentary_role']+=1
  with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)as db:
   for l,la,f,n0 in db.execute('select m.language,o.language, m.family,o.family from membership m join binding t on t.membership_id=m.id join model o on o.id=t.model_id where m.language in (\'en\',\'de\',\'ru\')'):
    require(l==la and f==n0,'existing binding crosses language/scope');exact[l,'bound_exact_ids']+=1
   archive_without_live_binding=db.execute("select m.id,m.language from membership m left join binding b on b.membership_id=m.id where m.language in ('en','de','ru') and b.model_id is null order by m.id").fetchall()
   for mid,l0 in archive_without_live_binding:
    live=db.execute('select payload from stage643_owner_scope_reapplication where id=?',(mid,)).fetchall()
    suspended=db.execute('select reason,provenance_payload from suspended_experimental_binding where scope=?',(mid,)).fetchall()
    require(len(live)==len(suspended)==1,'indexed active membership missing model or protected decision')
    note=json.loads(live[0][0])['note'];rs,ps=map(json.loads,suspended[0])
    require(note==rs and ps['proof_sha256']==note['source_audit_sha256'] and note['status']=='protected_owner_exclusion_applied_to_experiment' and
       note['automatic_reopening'] is False and note['scope']==mid and note['keep_archived_membership_and_frequency'],
       'suspended candidate is not the exact owner-protected archive-only outcome')
    exact[l0,'protected_archive_only_not_active']+=1
   for m,payload in db.execute("select model,payload from stage643_model_rank where json_extract(payload,'$.language') in ('en','de','ru')"):
    r=json.loads(payload);l=r['language']
    pr,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
    q=json.loads(pr);require(r[Y]==q['strict_recorded_representative'] and r['current_recorded_pool_status']==q['status'],'independent mirrored rank guard inconsistent')
    exact[l,'models']+=1; exact[l,'current_pool_only_strict']+=bool(r[Y]);exact[l,'global']+=bool(r['global_certified'])
    if r[Y]:
     require(q['representative_F_lower'] is not None and all(x[-1]<q['representative_F_lower']for x in q['recorded_competitors']),'not a strict interval bound')
    by_status[l][q['status']]+=1
   rr={}
   for t,pref in [('stage643_national_residual_reconciliation','residual-scope-coverage'),('stage643_national_archive_reconciliation','archived-set-coverage')]:
    raw=({x['id']:x['payload']for x in read(w/f'{lane}-{pref}.jsonl.gz')})
    stored={k:json.loads(v)for k,v in db.execute('select * from '+t)}
    require(stored==raw,'original targeted records omitted or duplicated')
    rr[t]=dict(count=len(stored),dispositions=dict(C((x.get('disposition')or x.get('status')or x.get('archived_residual')or 'unspecified')for x in stored.values())))
   require(tuple(z['count']for z in rr.values())==(36,23)and all(exact[l,'models']==n1 for l,n1 in approved.items()),'required baseline inventory drift')
   require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite state')
  ares[lane]=dict(pinned_sqlite_sha256=meta['database_sha256'],original_residual_and_archive_scope=rr,
    exact_by_language={l:{k:n0 for (la,k),n0 in sorted(exact.items())if l==la}for l in N},rank_by_language=comp,recorded_pool_state_counts=by_status,
    no_promoted_objective_uncertainty=True,typed_or_bare_counts_not_unique_words_or_senses=True)
 summary=dict(checkpoint_version=x0,condition='national_stage_remains_open',
    reason='Original residual and archived obligations were reconciled and active admitted memberships are bound; extant resolvable external/typed slots and source-specific frequency comparisons remain.',
    required_all_resolvable_future_work_must_be_accounted_for=True,lanes=ares,no_database_changes=True)
 require(all(data['rank_by_language'][l]['potentially_influences_current_recorded_representative']>0 for data in ares.values()for l in N),'refresh explicit open gate on genuine completion')
 out.write_text(canon(summary)+'\n');print(canon({'lanes':{l:d['exact_by_language']for l,d in ares.items()},'condition':summary['condition']}))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True)
 a=p.parse_args();run(a.national,a.version,dict(less=a.less,cond=a.cond),a.out)
