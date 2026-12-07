#!/usr/bin/env python3
"""Export all ranks, coverage and unresolved evidence without inventing frequencies.
This finalizes a recorded-data calculation, not universal family completeness.
"""
import collections as C,json,sqlite3,sys
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,MODEL_ALIASES
from resolve_head_ipm import require
from recorded_pool import classify

def run(index,external,approved,out):
 c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True)
 cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};require(len(cfg)==23 and sum(x['records'] for x in cfg.values())==8250110,'locked source census')
 for s,x in cfg.items():check(approved/s,x['sha256'],x['bytes'])
 expected={(i,s) for i,v in lex.items() for s,x in cfg.items() if x['language']==v['language']};actual={(i,s) for i,s in c.execute('select lexeme_id,source_id from ipm_lexeme_source')};rescan={(i,s) for i,s in c.execute('select lexeme_id,source_id from stage643_ipm_rescan')};require(expected==actual==rescan and len(actual)==56650,'source pair census')
 expected_scope=set(c.execute('select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on s.lexeme_id=m.lexeme_id'));actual_scope=set(c.execute('select * from stage643_membership_ipm'));require(expected_scope==actual_scope,'membership frequency census')
 bound=C.defaultdict(set)
 for m,i in c.execute('select b.model_id,m.lexeme_id from binding b join membership m on b.membership_id=m.id'):bound[MODEL_ALIASES.get(m,m)].add(i)
 rows={m:json.loads(p) for m,p in c.execute('select model,payload from stage643_model_rank')};require(len(rows)==3715 and all(bound.get(m,set())=={x['lexeme'] for x in r['documented_candidates']} for m,r in rows.items()) and not bound.keys()-rows.keys(),'canonical candidate roster')
 ex={(x['language'],x['word']):x for x in gzread(external)};internal={m:u for m,u in c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')};stats=C.Counter();lang=C.defaultdict(C.Counter);outrows=[];qflags=[];needs=C.Counter();evidence=[]
 for m,r in sorted(rows.items()):
  q=classify(r,ex,internal);status=q['status'];stats[status]+=1;lang[r['language']][status]+=1;recheck=r['new_or_changed_model_competitor_coverage_requires_recheck'];floor=max((x['F'][0] for x in r['documented_candidates']),default=0);poss=[]
  for i in r['possible_documented_representatives']:
   v=lex[i];unknown=[s for s,z in v['IPM'].items() if z[1] is None];wide=[s for s,z in v['IPM'].items() if z[1] is None or z[0]!=z[1]];poss.append(dict(lexeme=i,word=v['word'],F=v['F'],IPM=v['IPM'],unknown_upper_sources=unknown,interval_sources=wide))
  reason=[]
  if status=='documented_intervals_overlap':reason.append('recorded_IPM_constraints_permit_competing_maxima');reason.append('new_source_specific_lexical_or_POS_evidence_needed')
  if q['unbounded_or_overlapping_recorded_competitors']:reason.append('recorded_competitor_membership_model_or_frequency_not_discriminated')
  if recheck:reason.append('model_coverage_recheck_not_certified');qflags.append(m)
  if not poss:reason.append('no_admitted_model_candidate')
  if status=='unique_in_documented_and_current_recorded_pool':reason.append('strict_recorded_pool_maximum_proven')
  needs.update(reason);q.update(calculation_executed=True,documented_floor=floor,possible_candidate_evidence=poss,blocking_reasons=reason,coverage_recheck_required=recheck,global_certified=False);outrows.append(q)
 unbound=[dict(scope=s,lexeme=i,word=lex[i]['word'],F=lex[i]['F'],IPM=lex[i]['IPM'],prior_decision=json.loads(p)) for s,i,p in c.execute('select id,lexeme_id,payload from membership where id not in (select membership_id from binding) order by id')]
 out.mkdir(exist_ok=False,parents=True);gzwrite(out/'all-model-statuses.jsonl.gz',outrows);gzwrite(out/'unbound-membership-statuses.jsonl.gz',unbound)
 count=c.execute('select count(*) from binding').fetchone()[0];points,unknown,equal=c.execute('select sum(lexical_point_ipm is not null),sum(ipm_upper is null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();fexact=c.execute('select count(*) from ipm_lexeme where F_lower=F_upper').fetchone()[0]
 r=dict(index_sha256=sha(index),source_files=23,locked_source_rows=8250110,lexemes=len(lex),source_pairs=len(actual),source_pair_calculation_coverage=1.0,lexical_points=points,unknown_upper=unknown,equal_IPM_endpoints=equal,exact_F_lexemes=fexact,binding_rows=count,binding_frequency_rows=len(actual_scope),unbound_memberships=len(unbound),model_calculation_coverage=1.0,models=len(rows),statuses=dict(stats),language_statuses={l:dict(v) for l,v in sorted(lang.items())},recheck_flags=qflags,blocking_reasons=dict(needs),scope='recorded and pinned inputs only',global_certified=False,stage_completed=False,production_changed=False,output_hashes={p.name:sha(p) for p in sorted(out.iterdir())});(out/'final-calculation-receipt.json').write_text(canon(r)+'\n');print(canon(r));c.close()
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
