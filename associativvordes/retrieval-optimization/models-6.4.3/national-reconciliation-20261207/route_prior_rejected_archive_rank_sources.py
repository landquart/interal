#!/usr/bin/env python3
"""Locate already rejected exact archive sources behind potential rank blockers.

Do not reopen old exclusions or coalesce identities. Surviving numerical agreement
is only a retrieval lead until original live competitor provenance is exact.
"""
import argparse,collections,decimal,gzip,hashlib,json,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
LANG={'en','de','ru'}
def run(arc,frontier,out):
 require(digest(arc)=='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72','official original archive input required')
 source={};archive_choices=collections.defaultdict(list);decision={}
 with zipfile.ZipFile(arc)as a:
  def src(t):
   f='database/'+t+'.jsonl'
   for i,b in enumerate(a.open(f),1):yield dict(file=f,line=i,raw_sha256=sha(b),payload=json.loads(b))
  for d in src('decisions'):
   x=d['payload']
   if x['working_decision']=='excluded_from_working_register' and x['correction_status']=='removed':
    decision[x['membership_id']]=d
  for s in src('source_rows'):
   x=s['payload'];r=x['raw'];l=r['language']
   if l not in LANG:continue
   if x['locator']['file']=='registry_ipm_updated.tsv' and x['membership_id']:
    i=x['membership_id'].removeprefix('et11:membership:');source['et11:lexeme:'+i]=r['archived_model']
   if x['locator']['file']!='removed_ipm_updated.tsv' or x['membership_id']not in decision or not r.get('F_max') or not r.get('word'):continue
   fam=r['old_family']or r['family'];archive_choices[l,fam,r['word']].append(s)
 result=[];tally=collections.Counter()
 for lane in ('less','cond'):
  p=frontier/lane; file=p/f'{lane}-exact-recorded-competition.jsonl.gz'
  mod={z['model']:z for z in map(json.loads,gzip.open(p/f'{lane}-model-census.jsonl.gz','rb'))}
  for i,b in enumerate(gzip.open(file,'rb'),1):
   q=json.loads(b); l=q['language'];m=q['model'];w=q['ref']
   if l not in LANG or q['kind']!='external' or not q['comparator_can_affect_representative'] or not w:continue
   # Only exact case-sensitive archived spelling is a retrieval key.
   wd,*pos=w.split('\t',1); fam=q['family'].removeprefix('et11:family:')
   docs=mod[m]; recent={source.get(c['lexeme'])for c in docs['documented_candidates']}-{None,''}
   for s in archive_choices[l,fam,wd]:
    r=s['payload']['raw'];mid=s['payload']['membership_id']
    if pos and r['pos']!=pos[0]:continue
    try:
     f0=decimal.Decimal(r['F_max']);p10=decimal.Decimal(10)**f0.as_tuple().exponent
     same=decimal.Decimal(str(q['old_F_upper'])).quantize(p10)==f0
    except (decimal.InvalidOperation,ValueError):same=False
    already_model_corroborated=r['archived_model']in recent
    direct=any(any(v.get('word')==wd for v in x.get('possible_origins',[]))for x in q['prior_occurrences'])
    status='legacy_archived_coordinate_matches_model_and_display_precision_only'if same and already_model_corroborated and direct else 'same_named_prior_rejection_not_a_bound_rank_identity'
    tally[lane,l,status]+=1
    result.append(dict(status=status,lane=lane,language=l,model=m,legacy_reference=w,rank_line=i,rank_row_sha256=sha(b),rank=q,
      one_live_competitor_away=docs['records_still_open']==1,reason_is_preexisting_not_reopened=True,
      archived_exclusion=decision[mid],archived_source_row_locator=s['payload']['locator'],
      archived_source_physical_line=s['line'],archived_source_raw_sha256=s['raw_sha256'],
      source_display_precision_equals_current_old_upper=same,recent_admitted_candidates_corroborate_archived_model_label=already_model_corroborated,
      actual_typed_lexical_identity_and_rank_link_still_need_independent_review=True))
 result.sort(key=lambda q:(not q['one_live_competitor_away'],q['status'],q['language'],q['model'],q['legacy_reference'],q['rank_line']))
 out.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in result).encode(),mtime=0))
 return dict(counts=[[*k,v]for k,v in sorted(tally.items())],total_routing_links=len(result),
  one_blocker_candidates=sum(x['one_live_competitor_away']for x in result),distinct_old_exclusion_ids=len({x['archived_exclusion']['payload']['id']for x in result}),
  no_rank_membership_frequency_or_identity_mutations=True,worklist_sha256=digest(out))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('archive','frontier','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();print(canon(run(a.archive,a.frontier,a.out)))
