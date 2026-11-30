import assert from 'node:assert/strict';
import {writeFileSync,readFileSync} from 'node:fs';
import {collectInputs,readJson,local} from '../integration-stage-4.9/inputs.mjs';
import {compileScopedGraph} from './scoped-graph.mjs';
import {scopeKey,STATUS} from '../semantic-stage-4.6/engine.mjs';
import {metrics} from '../semantic-stage-4.6/development.mjs';
import {refreshFrequency} from '../frequency-stage-4.7/refresh.mjs';
import {readSourceLock} from '../frequency-stage-4.7/sources.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';

const [out]=process.argv.slice(2);assert.ok(out);
const start=process.hrtime.bigint(),baseline=await collectInputs(),t1=process.hrtime.bigint(),
  strict=await collectInputs({graphCompiler:d=>compileScopedGraph(d,{conflicts:'scope'})}),t2=process.hrtime.bigint(),
  candidate=await collectInputs({graphCompiler:compileScopedGraph}),t3=process.hrtime.bigint();
const k=r=>scopeKey(r.scope),strip=r=>{const x=structuredClone(r);if(x.semantic)delete x.semantic.diagnostics;return x};
const byScope=rows=>new Map(rows.map(r=>[k(r),r]));
const base=byScope(baseline.linguistic),alt=byScope(candidate.linguistic),conservative=byScope(strict.linguistic);
assert.equal(base.size,baseline.linguistic.length);assert.deepEqual([...base.keys()],[...alt.keys()]);assert.deepEqual([...base.keys()],[...conservative.keys()]);
const changed=[],losses=[],queue=[];
for(const [scope,a] of base){
 const b=alt.get(scope),c=conservative.get(scope);
 // Do not approve automatic changes on existing documentary cases.
 if(digest(strip(a))!==digest(strip(b))||digest(strip(a))!==digest(strip(c)))changed.push({scope,before:a.status,after:b.status,strict:c.status,baselineSemantic:a.semantic?.status,semantic:b.semantic?.status});
 if(a.linguisticStatus===STATUS.admissible&&b.linguisticStatus!==STATUS.admissible||a.status===STATUS.negative&&b.status!==STATUS.negative)losses.push(scope);
 const gaps=[];
 if(b.status===STATUS.conflict)gaps.push('contradictory_evidence');
 if(!b.identity?.senseVerified)gaps.push('exact_source_sense');
 if(b.gates&&(!b.gates.correspondence||!b.gates.historicalMorphology))gaps.push('correspondence_or_historical_morphology');
 if(b.gates&&!b.gates.semantic)gaps.push('documented_semantic_route');
 if(b.linguisticStatus===STATUS.admissible&&!b.lexicalHead)gaps.push('lexical_head');
 if(b.linguisticStatus===STATUS.admissible)gaps.push('frequency_refresh');
 if(b.reasons?.includes('element_lexical_type_requires_distinct_route'))gaps.push('normative_lexical_type');
 if(b.status!==STATUS.negative&&gaps.length)queue.push({scope,query:b.scope,status:b.status,gaps,reason:b.reasons,sourceRows:b.sourceRows??[],sources:b.sources??[],semantic:b.semantic??null});
}
assert.equal(losses.length,0,'documented decisions lost');
assert.equal(changed.length,0,'documentary replay changed: requires individual adjudication');
assert.deepEqual(baseline.review.metrics,candidate.review.metrics);
const lock=await readSourceLock(),attestations=await readJson(local('../frequency-stage-4.7/attestations.json'));
const f0=process.hrtime.bigint();
const fbase=await refreshFrequency({linguistic:baseline.linguistic,lock,attestations});
const f1=process.hrtime.bigint();
const fnew=await refreshFrequency({linguistic:candidate.linguistic,lock,attestations});
const f2=process.hrtime.bigint();
const frequencyDecision=r=>({scope:r.scope,status:r.status,head:r.lexicalHead,frequency:r.frequency,working:r.workingMembership});
assert.deepEqual(fbase.decisions.map(frequencyDecision),fnew.decisions.map(frequencyDecision),'frequency and working membership regression');
const freq=byScope(fnew.decisions);for(const q of queue){const d=freq.get(q.scope);q.frequency=d?.frequency??null;q.workingMembership=d?.workingMembership??false;
 if(q.workingMembership)q.gaps=q.gaps.filter(g=>g!=='frequency_refresh');
 else if(d?.frequency?.status==='confirmed')q.gaps=q.gaps.filter(g=>g!=='frequency_refresh');
}
const counts=(rows,fn)=>rows.reduce((a,r)=>{const key=fn(r);a[key]=(a[key]??0)+1;return a},{});
const working=fnew.decisions.filter(r=>r.workingMembership);
const report={schema:'interal-stage53-replay/1',scope:'open development documentary replay; no independent validation labels',sourceFingerprint:baseline.review.graphFingerprint,scopes:base.size,
 algorithms:{baseline:baseline.review.metrics,strict:strict.review.metrics,scoped:candidate.review.metrics},
 byLanguage:candidate.review.byLanguage,byClass:candidate.review.byClass,hard:candidate.review.hard,senseExactReplay:candidate.review.senseExactReplay,
 changed,losses,linguisticStatuses:counts(candidate.linguistic,r=>r.status),workingStatuses:counts(fnew.decisions,r=>r.status),
 workingMemberships:working.length,workingScopes:working.map(k),approvedFrequencySources:lock.sources.length,
 frequencyStatuses:counts(fnew.decisions,r=>r.frequency?.status??'not_evaluated'),
 queueByGap:counts(queue.flatMap(r=>r.gaps),r=>r),queue:queue.filter(r=>r.gaps.length),
 sourceLocked:true,validationUsed:false,independentTestUsed:false,productionChanged:false,
 // Archived comparison, not a fresh encoder run; model predictions do not prove membership.
 priorEncoder:JSON.parse(readFileSync(new URL('../../audit/associative-index-stage-4.6/acceptance.json',import.meta.url))).model};
atomic(out,report);
writeFileSync(out+'.performance.json',JSON.stringify({baselineMs:Number(t1-start)/1e6,strictMs:Number(t2-t1)/1e6,scopedMs:Number(t3-t2)/1e6,baselineFrequencyMs:Number(f1-f0)/1e6,scopedFrequencyMs:Number(f2-f1)/1e6,maxRSSKiB:process.resourceUsage().maxRSS})+'\n');
console.log(JSON.stringify({...report,queue:undefined,priorEncoder:undefined,byLanguage:undefined,byClass:undefined}));
