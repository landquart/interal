#!/usr/bin/env python3
"""Read every locked approved frequency list; no frequency-based membership labels."""
import argparse, collections as C, hashlib, json, sys
from decimal import Decimal
from pathlib import Path
from build import read, rows, write, jl, sha, REPO
def run(src,out,probability=False):
    prefix='probability' if probability else 'reviewed'
    reportname='probability-frequency-report.json' if probability else 'frequency-report.json'
    receiptname='probability-frequency-source-receipts.json' if probability else 'frequency-source-receipts.json'
    sys.path.insert(0,str(src/'source-snapshot/audit-code'))
    from audit import corpus_pairs, match_index, norm, folded, score
    records=rows(out/('probability-source-decisions.jsonl' if probability else 'reviewed.jsonl'))
    # Include disputed and negative examples too; frequency is independent.
    sources=[r for r in rows(src/'rebuilt/sources.jsonl') if r['kind']=='frequency_list']
    assert len(sources)==23
    expected=C.defaultdict(C.Counter)
    for s in sources:expected[s['language']][s['category']]+=1
    queries=C.defaultdict(list)
    for r in records:queries[r['language']].append(r)
    by=C.defaultdict(list);obs=[];receipts=[]
    def reject_duplicate_keys(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError('duplicate raw JSON key: '+str(k))
            result[k]=v
        return result
    for s in sorted(sources,key=lambda x:x['id']):
        b=(REPO/s['repository_path']).read_bytes()
        git=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        assert git==s['git_blob_sha'],s['name']
        h=hashlib.sha256(b).hexdigest()
        payload=json.loads(b,parse_float=Decimal,object_pairs_hook=reject_duplicate_keys)
        wanted={folded(r['lemma']) for r in queries[s['language']]}
        exact=C.defaultdict(set);fold=C.defaultdict(lambda:C.defaultdict(set));n=0
        for word,v in corpus_pairs(payload):
            assert v is not None;n+=1
            k=norm(word);f=folded(k)
            if f in wanted:exact[k].add(v);fold[f][k].add(v)
        assert n==s['record_count'],s['name']
        receipts.append({'source_id':s['id'],'language':s['language'],'category':s['category'],'sha256':h,'git_blob_sha':git,'records':n,'missing_policy':s['missing_policy']})
        for r in queries[s['language']]:
            word=r['lemma'];state,values=match_index(exact,fold,word);lo=hi=None
            if state=='exact':lo=hi=str(values[0]);status='observed_spelling'
            elif state=='absent' and s['missing_policy'].startswith('observed zero in full'):lo=hi='0';status='observed_zero_spelling'
            elif state=='absent':lo='0';status='truncated_or_unknown_absence'
            else:status='ambiguous_or_unverified_identity'
            item={'case_id':r['id'],'source_id':s['id'],'category':s['category'],'source_sha256':h,'lookup':word,'state':state,'status':status,'ipm_min':lo,'ipm_max':hi,'matched_spellings':{k:[str(v) for v in sorted(vv)] for k,vv in sorted(fold.get(folded(word),{}).items())},'scope':'literal_spelling_not_sense'}
            obs.append(item);by[r['id']].append(item)
        del payload,b,exact,fold
    outrows=[]
    for r in records:
        rr=by[r['id']];fl,fu=score(rr,expected[r['language']])
        outrows.append({'case_id':r['id'],'language':r['language'],'lemma':r['lemma'],'F_min':fl,'F_max':fu,'scope':'conditional_literal_F','sense_IPM':None,'A':None,'P':None,'membership_status':r['membership_status'],'positive_spelling_not_in_working_etalon':(r['membership_status']=='confirmed' and not r['working_spelling_present']) if 'working_spelling_present' in r else None,'scientific_representative_certified':False})
    jl(out/(prefix+'-frequency-observations.jsonl'),obs)
    jl(out/(prefix+'-conditional-F.jsonl'),outrows)
    write(out/receiptname,receipts)
    report={'source_count':len(receipts),'source_records_sum':sum(x['records'] for x in receipts),'observations':len(obs),'status':dict(sorted(C.Counter(x['status'] for x in obs).items())),'reviewed_cases':len(outrows),'positive_missing_spelling_conditional_F':[x for x in outrows if x['positive_spelling_not_in_working_etalon']],'rare_positive_literal_F_upper_le_25':[x['case_id'] for x in outrows if x['membership_status']=='confirmed' and x['F_max']<=25],'sense_IPM_certified':0,'scientific_representative_certified':0}
    write(out/reportname,report)
    write(out/'SHA256SUMS.json',{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='SHA256SUMS.json'})
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);a.add_argument('--probability',action='store_true');x=a.parse_args();run(x.source,x.output,x.probability)
