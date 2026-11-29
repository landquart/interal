"""Versioned literal-query frequency overlay; never infer lemma/sense identity or membership."""
import argparse,collections as C,json,hashlib
from pathlib import Path
from audit import score,possible
def rows(p):
    with p.open(encoding='utf-8') as f: return [json.loads(l) for l in f if l.strip()]
def put(p,items):
    with p.open('w',encoding='utf-8',newline='\n') as f:
        for i in items: f.write(json.dumps(i,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(db,audit,out):
    out.mkdir(parents=True,exist_ok=True)
    records={r['id']:r for r in rows(db/'frequency_records.jsonl')}
    sources={r['id']:r for r in rows(db/'sources.jsonl') if r['kind']=='frequency_list'}
    obs=rows(audit/'frequency_observations.jsonl');assert len(obs)==len(records)==len({r['frequency_id'] for r in obs})
    mem={r['id']:r for r in rows(db/'memberships.jsonl')}
    lex={r['id']:r for r in rows(db/'lexemes.jsonl')}
    aggs={r['membership_id']:r for r in rows(db/'frequency_aggregates.jsonl')}
    decisions={r['membership_id']:r for r in rows(db/'decisions.jsonl')}
    reps={r['model_id']:r for r in rows(db/'representatives.jsonl')}
    group=C.defaultdict(list);changes=[];by=C.defaultdict(list);counts=C.Counter()
    expected=C.defaultdict(C.Counter)
    for s in sources.values():expected[s['language']][s['category']]+=1
    for o in obs:
        r=records[o['frequency_id']]
        assert r['membership_id']==o['membership_id'] and r['source_id']==o['source_id']
        assert sources[r['source_id']]['git_blob_sha']==o['source_git_blob_sha']
        item={'frequency_id':r['id'],'membership_id':r['membership_id'],'source_id':r['source_id'],
              'category':r['category'],'ipm_min':o['ipm_min'],'ipm_max':o['ipm_max'],'status':o['status'],
              'literal_query':o['lookup'],'source_sha256':o['source_sha256']}
        by[r['membership_id']].append(item)
        if r['status']=='unavailable' and o['status'] in ('observed_spelling','observed_zero_spelling','truncated_or_unknown_absence'):
            changes.append({'id':r['id'],'membership_id':r['membership_id'],'old':{'status':r['status'],'ipm_min':r['ipm_min'],'ipm_max':r['ipm_max']},
              'new_literal_observation':item,'class':'previously_unrecorded_literal_query','evidence_locator':{'source_id':r['source_id'],'sha256':o['source_sha256'],'literal_key':o['lookup']},
              'affected':['literal_frequency_overlay','conditional_F'],'membership_or_model_change':False,'gold_frequency_change':False})
            counts['archive_literal_pair_additions']+=1
    output=[]; restore=[]; model_scores=C.defaultdict(dict)
    for mid,m in sorted(mem.items()):
        lang=lex[m['lexeme_id']]['language']
        rr=by[mid]
        assert len(rr)==sum(expected[lang].values())
        fl,fu=score(rr,expected[lang])
        old=aggs[mid]['recomputed']; old_min,old_max=old['F_min'],old['F_max']
        is_active=m['status']=='working_included'
        entry={'membership_id':mid,'family_id':m['family_id'],'family_label_id':m['family_label_id'],'language':lang,
               'conditional_F_min':fl,'conditional_F_max':fu,'source_F_min':old_min,'source_F_max':old_max,
               'A_min':None,'A_max':None,'P_min':None,'P_max':None,'conditional_P_upper_bound_if_A_in_0_100':fu,
               'scope':'literal_query_F_not_certified_lemma_or_sense','scientific_selection_allowed':False,
               'source_pairs':len(rr),'bounded_pairs':sum(x['ipm_max'] is not None for x in rr),
               'source_status':m['status'],'positive_literal_source_count':sum(x['ipm_min'] is not None and float(x['ipm_min'])>0 for x in rr)}
        output.append(entry)
        counts['active_rows' if is_active else 'archived_rows']+=1
        counts['active_or_archived_positive_literal_lower_bound']+=fl>0
        counts['archived_with_positive_literal_lower_bound']+=not is_active and fl>0
        counts['archive_F_not_full_unknown']+=not is_active and (fl>0 or fu<100-1e-10)
        if is_active and m['model_id']:model_scores[m['model_id']][mid]=(fl,fu)
        if decisions[mid]['exclusion_class']=='frequency_only':
            restore.append({'membership_id':mid,'family_label_id':m['family_label_id'],'language':lang,'lemma_candidate':lex[m['lexeme_id']]['lemma_candidate'],
                            'conditional_F_min':fl,'conditional_F_max':fu,'positive_literal_evidence':fl>0,'prior_reason':decisions[mid]['reason'],
                            'status':'review_independent_membership_and_lemma_identity','restored':False})
    conflicts=[]
    for model,s in sorted(model_scores.items()):
        p=possible(s);r=reps[model];old=r['membership_id']
        if len(p)!=1 or old not in p:
            conflicts.append({'model_id':model,'old_representative':old,'possible_representatives_conditional_on_literal_frequency':p,
                              'old_can_still_win':old in p,'certified':False})
    put(out/'conditional_frequency_aggregates.jsonl',output);put(out/'frequency_observation_change_history.jsonl',changes)
    put(out/'frequency_only_exclusion_review.jsonl',restore);put(out/'conditional_representative_review.jsonl',conflicts)
    report={'source_rows':len(output),'source_pairs':len(obs),'source_observations_sha256':sha(audit/'frequency_observations.jsonl'),
            'counts':dict(counts),'frequency_only_exclusions':len(restore),'frequency_only_with_positive_literal_evidence':sum(r['positive_literal_evidence'] for r in restore),
            'conditional_model_conflicts_or_ties':len(conflicts),'conditional_model_old_representative_not_possible':sum(not r['old_can_still_win'] for r in conflicts),
            'scientific_membership_changes':0,'scientific_lemma_frequency_changes':0,'scientific_representative_changes':0,
            'note':'Complete spelling-level overlay; unknown identity and truncation remain intervals. No A or P estimated. No threshold applied to membership.'}
    (out/'frequency_overlay_report.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print((out/'frequency_overlay_report.json').read_text())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--database',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();main(a.database,a.audit,a.output)
