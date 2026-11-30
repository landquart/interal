#!/usr/bin/env python3
"""Check specification completeness, input-lock and evidence readiness, not index quality."""
import argparse, hashlib, json, math, subprocess
from pathlib import Path
import reference as r
P=Path(__file__).parent
ROOT=P.parent.parent
def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(p):
    b=Path(p).read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def verify():
    lk=load(P/'input-lock.json');cat=load(P/'metric-catalog.json');cfg=load(P/'evaluation-config.json')
    for f,h in lk['repo_git_blobs'].items():assert blob(ROOT/f)==h,f
    comp=cat['components'];assert [c['id'] for c in comp]==[f'{i:02}' for i in range(1,21)]
    metrics={m['id']:m for c in comp for m in c['metrics']}
    assert len(metrics)==sum(len(c['metrics']) for c in comp)==117
    arch=load(ROOT/'audit/associative-index-stage-2.3/program.json')['architecture']
    entities={e['name'] for e in arch['entities']}
    cause={x['id'] for x in load(ROOT/'audit/associative-index-stage-2.3/registry.json')['causes']}
    linked_causes=set();linked_classes=set()
    for c in comp:
        assert set(c['entities'])<=entities,(c['id'],set(c['entities'])-entities)
        assert set(c['root_causes'])<=cause
        linked_causes.update(c['root_causes']);linked_classes.update(c['error_classes'])
        for m in c['metrics']:
            assert m['id'].startswith(c['id']+'.')
            assert m['formula'] in cat['primitives']
            assert all(m.get(k) for k in ('name','unit','inputs','reference_answer','limitations','interpretation'))
    assert linked_causes==cause and linked_classes==set(range(1,22))
    assert len(cfg['hard_gates'])==10
    for g in cfg['hard_gates']:assert set(g['metric_ids'])<=metrics.keys() and g['criterion']
    for g in cfg['quantitative']['minimum_and_target']:
        assert '.'.join(g['metric'].split('.')[:2]) in metrics
        assert 0<g['per_language_type_min']<=g['min']<=g['target']<=1 and g['reason']
    assert cfg['approval']['approved'] is False
    assert cfg['normative']['methodology_raw_sha256'] is None
    assert cfg['normative']['frequency']['weights']=={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
    assert cfg['normative']['association']['P']=='F*A/100'
    assert cfg['normative']['association']['A']=='primary Di'
    assert cfg['normative']['search']['levenshtein_max']=={'4-5':1,'6-8':2,'>8':'max(2,floor(length/4))'}
    assert cfg['normative']['search']['stopping'].startswith('all remaining upper F strictly below')
    assert set(cfg['languages'])=={'en','de','fr','es','it','ru'}
    controls=load(P/'control-cases.json');assert len(controls['arithmetic'])==11
    for x in controls['prior_controls']:
        assert set(x['metrics'])<=metrics.keys()
        j=load(ROOT/x['path'])
        if 'locator' in x:
            for k in x['locator'].strip('/').split('/'):j=j[k]
            assert j
        else:assert set(x['ids'])<={a['id'] for a in j['rows']}
    m=load(ROOT/'audit/associative-index-stage-3.1/results/manifest.json')
    st=load(ROOT/'audit/associative-index-stage-3.1/results/statistics.json')['stats']
    assert m['source_family_count']==140 and m['source_record_count']==13240 and m['independent_test_families']==[]
    assert st['development']['families']==112 and st['internal_validation']['families']==28
    assert st['development']['groups']==79 and st['internal_validation']['groups']==21
    assert st['independent_test']['groups']==0 and m['scientific_gold'] is False
    base=load(ROOT/'associativvordes/experimental-stage-3.2/results/report.json')
    prob=load(ROOT/'associativvordes/experimental-stage-3.2/results/probability-review-report.json')
    f1=load(ROOT/'associativvordes/experimental-stage-3.2/results/frequency-report.json')
    f2=load(ROOT/'associativvordes/experimental-stage-3.2/results/probability-frequency-report.json')
    assert base['source_scientific_status']=={'confirmed':2,'not_reviewed':13238}
    assert base['reviewed_status']=={'confirmed':54,'rejected':34,'insufficient_evidence':5}
    assert prob['review_status']=={'confirmed':99,'rejected':84,'insufficient_evidence':29,'not_reviewed':370}
    assert base['sample_n']==prob['queue_size']==582 and prob['reviewed_sense_observations']==212
    assert not base['gold_release'] and not prob['independent_gold'] and not prob['population_estimate_allowed']
    assert f1['source_count']==f2['source_count']==23 and f1['source_records_sum']==f2['source_records_sum']==8250110
    assert f1['sense_IPM_certified']==f2['sense_IPM_certified']==0
    assert f1['scientific_representative_certified']==f2['scientific_representative_certified']==0
    assert not base['all_normative_kinds_verified']
    tiers={"original_structural_reference":{"rows":13240,"independently_scoped_confirmed":2,"not_reviewed":13238,"gold_release":False},
           "purposeful_single_agent":{"rows":base['reviewed_total'],"status":base['reviewed_status'],"families":base['development_families']},
           "probability_frame":{"unit":"family-language-spelling","queue_size":582,"review_status":prob['review_status'],"by_evidence_tier":prob['by_evidence_tier'],"families":prob['reviewed_families'],"groups":prob['reviewed_groups'],"population_estimate_allowed":False},
           "frequency":{"sources":23,"observations":f1['observations']+f2['observations'],"sense_IPM_certified":0},
           "holdout":{"eligible_groups":0,"missing_nominal_groups":28,"missing_sign_test_scenario_groups":49}}
    readiness=[]
    for c in comp:
        for x in c['metrics']:
            a=x['id']
            if a in {'16.04','16.05'}:reason='No independent human A/recoverability observations.'
            elif a.startswith('19.') or a in {'09.08','18.05'}:reason='No matched measured full workload in stage 3.3; measure in 3.4 and later.'
            elif a in {'14.01','14.02','14.03','17.01','17.02','17.04'}:reason='No independently complete model candidate pools and sense-specific ranking/score gold.'
            elif a.startswith('15.'):
                reason='Locked literal frequency observations and arithmetic fixtures exist; no certified sense IPM and no evaluated new predictions.'
            elif a.startswith('16.') or a.startswith('17.') or a.startswith('18.'):
                reason='Accessible normative fragments and arithmetic/contract fixtures; exact methodology bytes, speaker/IPA tables and real adapter outputs required.'
            elif a.startswith('20.') or a.startswith('01.') or a=='02.04':
                reason='Structural locks and prior technical controls exist; actual run and source census required for index-quality gate.'
            else:reason='Working labels and diagnostic controls are not independently complete; no aligned new predictions and no certified blind frame.'
            readiness.append({'metric_id':a,'scientific_value':None,'scientific_status':'not_assessable_in_stage_3_3','reason':reason})
    q=[.85,.9,.95,.98,.995]
    planning={'zero_failure_independent_single_gate':{str(x):r.zero_failure_min_n(x) for x in q},'zero_failure_12_simultaneous_gates_example':{str(x):r.zero_failure_min_n(x,.05/12) for x in q},
        'paired_sign_p70_first_n_power80':next(n for n in range(1,200) if r.sign_power(n,.7)>=.8),
        'paired_mean_delta02_normal_planning':{str(s):math.ceil(((1.959963984540054+.8416212335729143)*s/.02)**2) for s in (.05,.10,.20)},
        'independent_binary_worst_case_wilson_halfwidth':{str(n):1.959963984540054*math.sqrt(.25/n)/(1+1.959963984540054**2/n)**.5 for n in (21,28,49,97)},
        'warning':'These are conditional planning scenarios, not actual sample sizes for all gates; no independence or variance assumed for existing data.'}
    return {'version':'3.3-readiness-v1','locked_repo_files':len(lk['repo_git_blobs']),'components':len(comp),'metrics':len(metrics),'root_causes_covered':len(linked_causes),'error_classes_covered':len(linked_classes),'hard_gates':len(cfg['hard_gates']),'proposed_quantitative_gates':len(cfg['quantitative']['minimum_and_target']),'approved':False,'scientific_release_eligible':False,'scientific_metrics_assessed':0,'labels':tiers,'planning':planning,'metric_readiness':readiness,'blockers':['No independent test groups or custodian','Incomplete gold, 370 pending spelling sample positions plus unresolved and unenumerated senses','No independent human A or sense IPM; no full model reference','Exact raw methodology version/speaker/phonetic data not locked','Actual engine evaluation and performance baseline belong to stage 3.4','Proposed engineering thresholds require owner approval'],'production_changed':False}
def examples():
    # Report values of synthetic fixtures; no evaluation of index output.
    f=r.frequency({'s':'subtitles','a':'normative','b':'normative','w':'web'},{k:{'state':'present','lo':x,'hi':x} for k,x in {'s':2.285175,'a':19.425828,'b':8.011577,'w':16.754638}.items()})
    return {'scope':'arithmetic fixtures only; not index performance','binary':r.binary(80,5,20,50),'finite_frame_bounds':r.finite_bounds(80,5,20,50,15,10),'F_regulaer_example':str(f['F'][0]),'association':{'A':75,'P':45,'A_bounds':[50,75],'P_bounds':[30,45]},'affix_F_at_3_IPM':str(r.f_score(3)),'unknown_status_example':r.membership(load(P/'control-cases.json')['arithmetic'][10]['input'],frame_closed=True),'sign_power_49_at_p70':r.sign_power(49,.7)}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('output',type=Path);x=a.parse_args()
    x.output.mkdir(parents=True,exist_ok=False)
    report=verify();dump(x.output/'readiness.json',report);dump(x.output/'examples.json',examples())
    dump(x.output/'SHA256SUMS.json',{q.name:sha(q) for q in sorted(x.output.iterdir())})
    print(json.dumps({k:v for k,v in report.items() if k!='metric_readiness'},ensure_ascii=False,sort_keys=True))
