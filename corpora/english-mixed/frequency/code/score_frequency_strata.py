#!/usr/bin/env python3
"""Score independent review of observed frequency strata, apart from the 800-position gate."""
import argparse,collections,hashlib,json
from pathlib import Path
import audit_stage5_final as rules
import stage1_build as base

def evaluate(path,out):
    info=json.loads((path/'selection-receipt.json').read_bytes());hidden=json.loads((path/'private-locator.json').read_bytes());by=collections.defaultdict(collections.Counter)
    expected=set();graded=set();packets=[];seen=set()
    for i,sha,n in info['reviewer_packet_sha_and_count']:
        rs=path/f'frequency-spot-{i}.json';ans=path/f'frequency-spot-{i}-review.json'
        if base.strong(rs)!=sha:raise ValueError('unsighted packet SHA changed')
        cases={q['case']:q for q in json.loads(rs.read_bytes())}
        r=json.loads(ans.read_bytes())
        if len(cases)!=n or expected.intersection(cases):raise ValueError('duplicate or invalid expected cases')
        if type(r)!=list or {z['case'] for z in r}!=cases.keys() or len(r)!=len(cases):raise ValueError('missing or mismatched claimant labels')
        expected.update(cases);packets.append({'packet':i,'contexts':n,'review_sha256':base.strong(ans)})
        for z in r:
            key=z['case'];y=hidden[key];stem=y['stratum'];want=y['opaque_ref'][-2:]; judged=by[stem];judged['contexts']+=1
            if key in seen:raise ValueError('same context twice')
            seen.add(key)
            if z.get('abstain'):
                judged['insufficient_context']+=1
                continue
            l,p=z['lemma'],z['upos']
            if p not in {'ADJ','ADP','ADV','AUX','CCONJ','DET','INTJ','NOUN','NUM','PART','PRON','PROPN','PUNCT','SCONJ','SYM','VERB','X'} or not isinstance(l,str) or not l:raise ValueError('incompatible review fields')
            lm=rules.key(l)==rules.key(want[0]);up=p==want[1];old=(rules.key(want[0]),want[1]);alt={(rules.key(t[0]),t[1]) for t in z.get('alternatives',[])}
            judged['comparable']+=1;judged['strict_lemma_agreement']+=int(lm);judged['strict_UPOS_agreement']+=int(up)
            judged['strict_joint_agreement']+=int(lm and up);judged['joint_including_accepted_analyses']+=int((lm and up) or old in alt)
            graded.add(key)
    if expected!=seen or expected!=set(hidden) or len(expected)!=info['real_contexts_materialized']:raise ValueError('actual frame set not fully reviewed')
    m={'supplementary_frequency_strata_audit':True,'model_reviewers_not_humans':True,'selection_receipt_sha256':base.strong(path/'selection-receipt.json'),
       'unbiased_population_accuracy_claimed':False,'reviewed_contexts':len(expected),'scorable_contexts':len(graded),'requested':info['requested'],
       'unavailable_reserved_or_outside_confirmed_POS':info['unavailable_in_disjoint_fold'],'criteria':'One positively counted observed occurrence per sampled key, no Stage7 locked 800 case, category ranges prefixed and independent reviewer packet SHA fixed before judgment.',
       'results_by_frequency_stratum':{k:dict(v) for k,v in sorted(by.items())},'model_judgment_files':packets}
    base.put_json(out,m);print(base.dump(m))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('private_review_dir',type=Path);a.add_argument('aggregate_report',type=Path);x=a.parse_args();evaluate(x.private_review_dir,x.aggregate_report)

