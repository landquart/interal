#!/usr/bin/env python3
"""Read-only acceptance audit: live admitted bindings separate from protected archive and ranking."""
import argparse,collections,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en','de','ru'}
def audit(path,lane):
 counters=collections.defaultdict(collections.Counter); exceptions=[];unstable=[]
 with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
  R={i:json.loads(p) for i,p in db.execute('select id,payload from residual')}
  A=collections.Counter()
  for i,s,f,l,p,b in db.execute("""select m.id,m.sense_id,m.family,m.language,m.payload,b.model_id
     from membership m left join binding b on m.id=b.membership_id
    where m.language in ('en','de','ru') order by m.id"""):
   q=json.loads(p)
   counters[l]['preserved_live_table_rows']+=1
   if not b:
    e=R.get(i)
    if e and e.get('status')=='protected_owner_exclusion_applied_to_experiment' and not e.get('automatic_reopening') and e.get('keep_archived_membership_and_frequency'):
     counters[l]['protected_exclusion_preserved_without_binding']+=1
     exceptions.append(dict(scope=i,sense=s,family=f,language=l,word=q['word'],reason=e['reason'],
                          classification='owner_exclusion_preserved_no_required_admitted_binding'))
     continue
    counters[l]['open_unbound_live_scope']+=1
    unstable.append(dict(scope=i,sense=s,family=f,language=l,word=q.get('word'),reason=(e or {}).get('status')))
    continue
   counters[l]['confirmed_live_scopes_with_binding']+=1
   model_id,lg,f0=db.execute('select id,language,family from model where id=?',(b,)).fetchone()
   require((model_id,lg,f0)==(b,l,f),'cross-family/language active binding')
   if (expect:=q.get('documented_model')) and expect!=b:counters[l]['older_provenance_distinct_from_current_binding']+=1
  res=list(db.execute('select id,payload from stage643_national_residual_reconciliation order by id'))
  ars=list(db.execute('select id,payload from stage643_national_archive_reconciliation order by id'))
  require(len(res)==36 and len(ars)==23,'original national residual/archival scope changed')
  for i,p in ars:
   z=json.loads(p);A[z['disposition']]+=1
  toc={}
  for l in sorted(N):
   toc[l]=dict(counters[l])
  return dict(lane=lane,index_sha256=digest(path),memberships=toc,protected_archive_exceptions=exceptions,live_unbound_needing_work=unstable,
   original_residual_scopes=len(res),original_archive_groups=len(ars),archive_dispositions=dict(A),
   external_comparison_or_frequency_completion_not_inferred=True,global_index_acceptance_inferred=False)
def main():
 p=argparse.ArgumentParser()
 for k in ('less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 res={}
 for l in ('less','cond'):
  x=audit(getattr(a,l),l);res[l]=x
  (a.out/f'{l}.json').write_text(canon(x)+'\n')
 print(canon(res))
if __name__=='__main__':main()
