"""Fail-closed scientific preflight. Never opens a closed projection or labels."""
import argparse, hashlib, json, pathlib, subprocess, sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(p): return json.loads(pathlib.Path(p).read_bytes())
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def git(*a): return subprocess.check_output(['git',*a],cwd=ROOT,text=True).strip()
def atomic(p,data):
    p=pathlib.Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    b=(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if p.exists():
        if p.read_bytes()!=b: raise ValueError('immutable output differs: '+str(p))
        return
    tmp=p.with_suffix(p.suffix+'.partial')
    with tmp.open('xb') as f: f.write(b); f.flush(); __import__('os').fsync(f.fileno())
    tmp.replace(p)
def verify_freeze(f):
    base=f['candidateSHA']
    if git('rev-parse',base+'^{tree}')!=f['candidateTree']: raise ValueError('candidate tree mismatch')
    for p,h in f['treePins'].items():
        if git('rev-parse',base+':'+p)!=h: raise ValueError('frozen tree mismatch '+p)
    diff=git('diff','--name-only',base,'HEAD').splitlines()
    allowed=('associativvordes/experiments-stage-5.5/','audit/associative-index-stage-5.5/')
    if any(not (p.startswith(allowed) or p=='.github/workflows/associative-index-stage-55.yml') for p in diff):
        raise ValueError('algorithm, data or protocol changed after freeze')
    if git('status','--porcelain','--untracked-files=no'): raise ValueError('dirty tracked checkout')
    hashes={}
    for p,h in f['configBlobPins'].items():
        if git('hash-object',p)!=h: raise ValueError('configuration changed '+p)
        hashes[p]=sha(ROOT/p)
    return hashes
def evaluate_gate(f,acceptance,protocol,stats,config,validation,source_state):
    sc=acceptance['scientific_acceptance']
    missing=[]
    if sc['status']!='accepted' or validation.get('independentReviews',0)<=0: missing.append('SA01_independent_validation')
    t=f['independentTest']
    if not (t['version'] and t['opaqueCommitment'] and t['custodian'] and t['accessLog'] and t['authorized'] and t['certifiedGroups']>0 and stats['groups']>0 and protocol['sealed_executor_status']=='available'): missing.append('SA02_sealed_custodian')
    if not (f['approvedQuantitativeCriteria'] and config['approval']['approved']): missing.append('SA03_quantitative_approval')
    if not source_state.get('allRequiredSourcesAvailable',False): missing.append('G01_sources')
    if source_state.get('unresolvedCriticalComponents',True): missing.append('critical_components')
    # The working evaluator deliberately has no closed-test execution capability.
    if protocol['working_cli']['independent_test'] is not False: raise ValueError('working CLI must not expose independent test')
    return {'status':'blocked' if missing else 'eligible_for_separate_custodian_review_only','blockers':missing,'independentExecutionAuthorized':False,'independentTestUsed':False,'productionChanged':False}
def main(out):
    f=read(HERE/'freeze.json'); hashes=verify_freeze(f)
    ev=HERE.parent/'evaluation-stage-3.4'; c=read(HERE.parent/'evaluation-stage-3.3/evaluation-config.json')
    a=read(ev/'stage-3-acceptance.json'); p=read(ev/'custodian-protocol.json'); inp=read(ev/'input-lock.json')
    stats=read(ROOT/'audit/associative-index-stage-3.1/results/statistics.json')['stats']
    hand=read(ev/'scientific-acceptance-handoff.json')['validation_packet']
    s54=read(ROOT/'audit/associative-index-stage-5.4/final-receipt.json')
    gate=evaluate_gate(f,a,p,stats['independent_test'],c,{'independentReviews':hand['independent_reviews_received']},{'allRequiredSourcesAvailable':False,'unresolvedCriticalComponents':True})
    gate.update({'certifiedGroups':stats['independent_test']['groups'],'independentReviews':hand['independent_reviews_received'],'validationFamilies':stats['internal_validation']['families'],'validationGroups':stats['internal_validation']['groups'],'validationRows':stats['internal_validation']['active_membership_rows'],'developmentFamilies':stats['development']['families'],'developmentGroups':stats['development']['groups'],'methodologyRawSHA256':c['normative']['methodology_raw_sha256'],'hardGates':c['hard_gates'],'quantitativeCriteria':c['quantitative'],'statistics':c['statistical'],'currentBlockers':s54['blockers']})
    atomic(out/'preflight.json',gate)
    atomic(out/'provisional-release-manifest.json',{'freeze':f,'configurationSHA256':hashes,'inputLock':inp,'statisticalProtocol':c['statistical'],'methodology':c['normative'],'preflight':gate['status'],'independentTestVersion':None,'scientificRelease':False,'runtimePolicy':{'node':'24','python':'3.11','freshGenerativeCalls':False,'repeatDeterministicOutputs':True,'encoder':'diagnostic; numerical nondeterminism documented'}})
    print(json.dumps({k:v for k,v in gate.items() if k not in ('hardGates','quantitativeCriteria','statistics')},ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=pathlib.Path);main(p.parse_args().out)
