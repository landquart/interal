#!/usr/bin/env python3
"""Read recorded anonymous comparisons and isolate exact source-locator work, no rank mutation."""
import argparse,collections,gzip,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
ALIASES={'stage643:model:ver:en:latin-pivot:uerax':'stage643:model:ver:en:latin-pivot:verax'}
def plan(dbfile,lane):
 stats=collections.Counter(); data=[]
 with sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro',uri=True) as db:
  raw=collections.defaultdict(list);pages=collections.defaultdict(dict)
  for mid,l,p in db.execute("select id,language,payload from model where language in ('en','de','ru') order by id"):
   m=ALIASES.get(mid,mid);raw[m].append((mid,l,sha(p.encode()),json.loads(p).get('prior_frontier') or {}))
  sq="select model,ordinal,payload from stage643_prior_frontier_bound where rank_table='stage643_model_rank' order by model,ordinal"
  for m,i,p in db.execute(sq):pages[m][i]=(sha(p.encode()),json.loads(p))
  for m,r,b in db.execute("""select r.model,r.payload,p.payload from stage643_model_rank r join stage643_current_recorded_pool p on p.model=r.model
                             where p.rank_table='stage643_model_rank' order by r.model"""):
   rank,p=json.loads(r),json.loads(b); l=p['language']
   if l not in {'en','de','ru'}:continue
   source=[x for x in p['recorded_competitors'] if x[0].startswith('prior:')]
   open_prior=rank['open_prior_competitors']; orig=rank.get('prior_frontier_original_competitors',[])
   complete=bool(orig) and len(orig)==len(open_prior) and all(
       (pages[m][i][1]['prior']==o and pages[m][i][1]['reconciled']==open_prior[i]) if i in pages[m] else o==open_prior[i]
       for i,o in enumerate(orig))
   if collections.Counter((x[0][6:],x[1],x[3]) for x in source)!=collections.Counter(map(tuple,open_prior)):
    stats[l,'current_pool_prior_list_difference_kept_distinct']+=1
    complete=False
   local_by=collections.defaultdict(list)
   for i,z in enumerate(open_prior):local_by[tuple(z)].append(i)
   group=collections.defaultdict(list)
   for i,z in enumerate(p['recorded_competitors']):
    k,ref,a,f=z
    if not k.startswith('prior:'):continue
    group[k,ref,a,f].append(i)
   for (k,ref,original_F,edge),ords in sorted(group.items(),key=lambda z:canon(z[0])):
    oldk=k.removeprefix('prior:')
    raw_group={}
    def all_orig(f):
     return [dict(origin_model=mid,ordinal=n,source_model_sha256=pin,word=x.get('word'),original_upper_F=x.get('upper_F',100))
       for mid,lang,pin,ps in raw[m] if lang==l for n,x in enumerate(ps.get(oldk,[]))
       if x.get('scope')==ref and x.get('upper_F',100)>=f]
    actual=[]; envelope_kind='conservative_live_F_origin_union'
    if complete and len(ix:=local_by[oldk,ref,edge])==len(ords):
     exact=[]
     for j in ix:
      if j not in pages[m]:
       exact.append(dict(envelope_kind='raw_locked_scope',values=all_orig(edge),prior_payload=None));continue
      pin,x=pages[m][j]; row=all_orig(x['prior'][2]); aux=[]
      for a in x['origin_candidates']:
       match=[r for r in row if (r['origin_model'],r['ordinal'],r['word'])==(a['origin_model'],a['ordinal'],a['word'])]
       require(len(match)==1,'persisted exact prior example refers to nonexistent raw source')
       aux.append(match[0]|dict(source_certified_F_upper=a['upper']))
      if not aux or len(aux)!=len(row):
       exact=[];break
      exact.append(dict(envelope_kind='validated_original_prior_floor_receipts',values=aux,prior_payload=pin))
     if len(exact)==len(ords):
      actual=exact;envelope_kind='exact_old_prior_tuple_reconciles_every_ordinal'
    if not actual:actual=[dict(envelope_kind=envelope_kind,values=all_orig(edge),prior_payload=None)for _ in ords]
    sets=[{q['word'] for q in x['values']} for x in actual]; union=set().union(*sets)
    if ref is not None:status='typed_or_archival_reference'
    elif not union or None in union:status='missing_literal_origin_open'
    elif len(union)>1:status='multiple_literal_origins_keep_joint'
    else:status='single_literal_only_source_check_required'
    stats[l,status]+=len(ords)
    impact=p['representative_F_lower'] is None or edge>=p['representative_F_lower']
    rec=dict(lane=lane,language=l,model=m,kind=k,reference=ref,old_F_upper=original_F,current_F_upper=edge,
       incumbent_F_lower=p['representative_F_lower'],eligible_overlap=impact,exact_pool_ordinals=ords,
       model_rank_payload_sha256=sha(r.encode()),comparison_pool_payload_sha256=sha(b.encode()),exact_conservative_origins=actual,
       shape=status,possible_literal_count=len(union-{None}),literal_names=sorted(union-{None}),
       no_POS_assignment_current_census_or_admission_not_inferred=True,no_rank_mutation=True)
    data.append(rec)
 return data,{l:{k:n for (c,k),n in sorted(stats.items()) if l==c} for l in ('en','de','ru')}
def main():
 p=argparse.ArgumentParser()
 for k in ('less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[];stats={}
 for l in ('less','cond'):
  r,s=plan(getattr(a,l),l);rows+=r;stats[l]=s
 rows.sort(key=lambda q:(q['shape']!='single_literal_only_source_check_required',not q['eligible_overlap'],-len(q['exact_pool_ordinals']),
                       q['language'],q['model'],q['lane'],q['exact_pool_ordinals']))
 f=a.out/'current-prior-origin-envelope-triage.jsonl.gz'
 f.write_bytes(gzip.compress(''.join(canon(row)+'\n' for row in rows).encode(),mtime=0))
 result=dict(lane_counts=stats,unique_envelope_groups=len(rows),artifact_sha256=digest(f),base={l:digest(getattr(a,l))for l in ('less','cond')},
     not_a_lexical_POS_assignment_or_retirement=True)
 (a.out/'receipt.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':main()
