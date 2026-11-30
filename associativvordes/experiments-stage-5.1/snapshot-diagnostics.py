"""Diagnose actual 4.9 decision bottlenecks and counterfactual shortcuts.

All counterfactuals are read-only: they describe the consequences of ignoring
evidence obligations, not alternative normative criteria or accepted claims.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'evaluation-stage-3.4'))
from artifacts import atomic
from inputs import canonical, digest

BUCKETS = ('working', 'frequencyPending', 'deferred', 'excluded')
ADMISSIBLE = 'linguistically_admissible'
GATE_STAGE = {
    'existence': 'lexeme_identity', 'sense': 'sense_and_homonymy',
    'correspondence': 'national_correspondence',
    'historicalMorphology': 'etymology_and_morphology',
    'admissibleForm': 'national_correspondence', 'nonDeformed': 'national_correspondence',
    'semantic': 'semantics', 'consistent': 'conflict'
}

def read(path):
    return json.loads(path.read_bytes())

def read_envelope(snapshot, name, fingerprint):
    e = read(snapshot / (name + '.json'))
    if e['stage'] != name or e['input'] != fingerprint:
        raise ValueError('incompatible snapshot envelope')
    # The JS digest includes a canonicalization contract not duplicated here.
    # The exact snapshot bytes are pinned in the output and verified by 4.9
    # before this diagnostic is called in CI.
    return e['payload']

def group(rows, keys):
    result = defaultdict(list)
    for row in rows:
        result[keys(row)].append(row)
    return {str(k): len(v) for k,v in sorted(result.items(), key=lambda x:str(x[0]))}

def analyze(snapshot):
    lock = read(snapshot / 'source-lock.json')
    envelope = read(snapshot / 'experimental-index.json')
    fp = envelope['input']
    index = read_envelope(snapshot, 'experimental-index', fp)
    if index['sourceFingerprint'] != fp:
        raise ValueError('source fingerprint differs')
    rows = [(bucket, row) for bucket in BUCKETS for row in index[bucket]]
    if len({r['id'] for _,r in rows}) != len(rows):
        raise ValueError('duplicate scoped identity')
    sources = {r['id']:r for r in lock['approvedSources']}
    models = {r['scope']:m['id'] for m in index['modelRegistry']['models'] for r in m['readings']}
    if len(models) != sum(len(m['readings']) for m in index['modelRegistry']['models']):
        raise ValueError('duplicate model assignment')
    discovery=read_envelope(snapshot,'family-discovery',fp)
    carriers={(f['elementId'],c['language'],c['lemma']) for f in discovery['families'] for c in f['candidates']}
    scope_fields=('familyId','unregisteredScopeId','elementId','language','lexemeId','senseId','nationalForm')
    exact={tuple(s.get(k) for k in scope_fields) for f in discovery['families'] for c in f['candidates'] for s in c['scopes']}
    plans={p['elementId']:p for p in index['plans']}
    selected={m['representative'] for m in index['modelRegistry']['models'] if m['representative']}
    diagnoses = []
    for bucket,r in rows:
        scope=r['scope']
        frequency=r['frequency']
        observations=frequency.get('observations',[])
        for obs in observations:
            source=sources[obs['sourceId']]
            if source['sha256']!=obs['sourceSHA256'] or source['language']!=scope['language']:
                raise ValueError('frequency source outside lock/scope')
        ling=r.get('linguisticStatus')==ADMISSIBLE
        positive_spelling=any(match['ipm']>0 for obs in observations for match in obs.get('matches',[]))
        confirmed=frequency['status']=='confirmed'
        registered=bool(scope['familyId'])
        head=bool(r.get('lexicalHead'))
        working=bool(r['workingMembership'])
        plan=plans[scope['elementId']]
        policy=plan['policy']
        root_decision=policy.get('rootDecision') or {}
        gates=r.get('gates',{})
        found=(scope['elementId'],scope['language'],scope['lemma']) in carriers
        exact_found=tuple(scope.get(k) for k in scope_fields) in exact
        trace={
            'lexical_type':root_decision.get('lexicalType') if plan['kind']=='root' else 'grammatical_function_review',
            'normative_root':(root_decision.get('morphology') or {}).get('status') if plan['kind']=='root' else 'not_applicable',
            'lexeme_identity':gates.get('existence'),'sense_and_homonymy':gates.get('sense'),
            'candidate_search':found,'exact_candidate_scope':exact_found,
            'etymology':bool(r.get('etymologicalPaths')),'morphology':bool(r.get('morphologicalAnalysis')),
            'national_correspondence':(r.get('correspondence') or {}).get('status'),
            'semantics':(r.get('semantic') or {}).get('status'),'lexical_head':head,
            'frequency':frequency['status'],'model':models.get(r['id']),
            'representative':r['id'] in selected,'association':(r.get('association') or {}).get('status')}
        missing=sorted({GATE_STAGE.get(g,g) for g,v in r.get('gates',{}).items() if v is False})
        if not registered: missing.append('normative_family_registration')
        if ling and not head: missing.append('lexical_head')
        if ling and not confirmed: missing.append('frequency')
        if ling and r['id'] not in models: missing.append('model')
        if ling and not (r.get('association') or {}).get('reviewComplete'): missing.append('association')
        # A failed downstream gate is an observed blocker. It is not proof
        # that it was the earliest causal error.
        diagnoses.append({'id':r['id'],'family':scope['familyId'],'element':scope['elementId'],
            'language':scope['language'],'lemma':scope['lemma'],'elementKind':r.get('elementKind'),
            'bucket':bucket,'linguisticAdmissibility':ling,'registered':registered,'head':head,
            'frequencyConfirmed':confirmed,'positiveSpelling':positive_spelling,'working':working,
            'model':models.get(r['id']),'associationReviewed':bool((r.get('association') or {}).get('reviewComplete')),
            'frequencyStatuses':dict(Counter(o['status'] for o in observations)),
            'trace':trace,'blockers':missing,'reasonCodes':r['reasons'],
            'diagnosticKind':'documented_exclusion' if bucket=='excluded' else 'unresolved_or_incomplete' if not working else 'working',
            'rootCauseStatus':'observed_blockers_not_causal_proof',
            'sourceRows':r.get('sourceRows',[]),
            'counterfactuals': {
                'replace_allocation_with_spelling': ling and registered and head and positive_spelling,
                'ignore_head': ling and registered and confirmed,
                'ignore_head_and_replace_allocation': ling and registered and positive_spelling,
                'ignore_head_and_frequency': ling and registered
            }})
    admissible=[r for r in diagnoses if r['linguisticAdmissibility']]
    working_ids={r['id'] for r in diagnoses if r['working']}
    scenarios={}
    for name in diagnoses[0]['counterfactuals']:
        proposed={r['id'] for r in diagnoses if r['counterfactuals'][name]}
        scenarios[name]={'count':len(proposed),'additionalUnprovenWorkingClaims':sorted(proposed-working_ids),
                         'lostWorking':sorted(working_ids-proposed),'decision':'block_unsupported_shortcut'}
    # Actual reviewed derivation chains: compare terminal-only versus the
    # already documented first significant component. No new proof labels.
    model_rows=[]
    for m in index['modelRegistry']['models']:
        for r in m['readings']:
            tails={a['chain'][-1].get('component') if a['chain'] else None for a in r['alternatives']}
            terminal=next(iter(tails)) if len(tails)==1 else None
            model_rows.append({'scope':r['scope'],'family':m['familyId'],'language':m['language'],
                'lemma':r['lemma'],'documentedComponent':m['component']['id'],
                'terminalComponent':terminal,'matches':terminal==m['component']['id'],
                'routes':r['alternatives'],'evidence':r['evidence']})
    model_metrics={'readings':len(model_rows),'terminalResolved':sum(bool(r['terminalComponent']) for r in model_rows),
        'terminalExact':sum(r['matches'] for r in model_rows),'terminalWrong':sum(bool(r['terminalComponent']) and not r['matches'] for r in model_rows),
        'terminalUnknown':sum(not r['terminalComponent'] for r in model_rows),
        'status':'documentary replay, not independent gold'}
    # Directly enumerate source-state and pipeline-blocker strata.
    stats={'scopedDecisions':len(diagnoses),'admissible':len(admissible),
        'registeredAdmissible':sum(r['registered'] for r in admissible),
        'admissibleWithHead':sum(r['head'] for r in admissible),
        'admissibleWithFrequency':sum(r['frequencyConfirmed'] for r in admissible),
        'admissibleWithPositiveSpelling':sum(r['positiveSpelling'] for r in admissible),
        'unallocatedPositiveSpelling':sum(r['positiveSpelling'] and not r['frequencyConfirmed'] for r in admissible),
        'working':len(working_ids),
        'blockerCounts':dict(Counter(b for r in diagnoses for b in r['blockers'])),
        'frequencyObservationStatuses':dict(sum((Counter(r['frequencyStatuses']) for r in diagnoses),Counter())),
        'byLanguage':{l:{'admissible':sum(r['language']==l for r in admissible),
            'working':sum(r['language']==l and r['working'] for r in diagnoses),
            'blockers':dict(Counter(b for r in diagnoses if r['language']==l for b in r['blockers']))} for l in index['languages']},
        'routeStates':group(index['plans'],lambda r:r['policy']['state'])}
    return {'schema':'interal-stage51-snapshot-diagnostics/1','sourceFingerprint':fp,
        'indexFingerprint':index['fingerprint'],'sourceLockSHA256':digest((snapshot/'source-lock.json').read_bytes()),
        'indexArtifactSHA256':digest((snapshot/'experimental-index.json').read_bytes()),
        'implementationSHA256':digest(Path(__file__).read_bytes()),'split':'development_diagnostic',
        'independentTestUsed':False,'stats':stats,'counterfactuals':scenarios,'modelMetrics':model_metrics,
        'modelRows':model_rows,'diagnoses':diagnoses,'absoluteRecall':None,
        'statisticalStatus':'descriptive_documentary_frame'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    atomic(a.output,canonical(analyze(a.snapshot)))

if __name__=='__main__':
    main()
