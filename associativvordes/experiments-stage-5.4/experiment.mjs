import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync,statSync} from 'node:fs';
import {join} from 'node:path';
import {gunzipSync} from 'node:zlib';
import {collectInputs,readJson,local} from '../integration-stage-4.9/inputs.mjs';
import {discoverDiagnosticFamilies} from '../integration-stage-4.9/discovery.mjs';
import {discoverOptimizedFamilies} from '../experiments-stage-5.2/discovery-runtime.mjs';
import {compileScopedGraph} from '../experiments-stage-5.3/scoped-graph.mjs';
import {reviewCompiler} from '../experiments-stage-5.3/review-overlay.mjs';
import {extendPending,attachAssociationRequests} from '../experiments-stage-5.3/completion.mjs';
import {refreshFrequency} from '../frequency-stage-4.7/refresh.mjs';
import {readSourceLock} from '../frequency-stage-4.7/sources.mjs';
import {discoverModels} from '../model-stage-4.8/discovery.mjs';
import {buildModelRegistry} from '../model-stage-4.8/registry.mjs';
import {evaluateControls} from '../model-stage-4.8/experiment.mjs';
import {oracleTrace,selectionControls} from '../model-stage-4.8/selection-controls.mjs';
import {partitionIndex,auditIndex} from '../integration-stage-4.9/index.mjs';
import {STATUS,scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';
import {modelClassifier} from './classifier.mjs';
import {makeSourceCache} from './source-cache.mjs';
import {protectOpenFrontier,rankBounded} from './selection.mjs';
const json=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
const now=()=>Number(process.hrtime.bigint())/1e6;
const dir=process.argv[2];assert.ok(dir);mkdirSync(dir,{recursive:true});
const config=json('./configuration.json'),lock=await readSourceLock(),attestations=json('../frequency-stage-4.7/attestations.json'),proposals=json('../discovery-stage-4.5/model-cache.json'),controls=json('../model-stage-4.8/controls.json');
const cache=makeSourceCache(),sourceLoader=cache.load.bind(cache),timings={},lookupStats={};
const run=async(name,fn)=>{const a=now(),cpu=process.cpuUsage(),mem=process.memoryUsage().rss;const r=await fn();timings[name]={wallMs:now()-a,cpuMicros:Object.values(process.cpuUsage(cpu)).reduce((a,b)=>a+b,0),rssBefore:mem,rssAfter:process.memoryUsage().rss,maxRSSKiB:process.resourceUsage().maxRSS};return r};
const base=await run('input49',()=>collectInputs());
const native=await run('input53',()=>collectInputs({graphCompiler:reviewCompiler(json('../experiments-stage-5.3/source-reviews.json').reviews)}));
const extended=extendPending(native);
const enhanced={...native,linguistic:attachAssociationRequests(extended.linguistic,native.plans).decisions};
const prepare=x=>attachAssociationRequests(x.linguistic,x.plans).decisions;
const old=await run('frequency49_scan',()=>refreshFrequency({linguistic:prepare(base),lock,attestations,sourceLoader,lookupStats:lookupStats.old={}}));
const stage53=await run('frequency53_scan',()=>refreshFrequency({linguistic:enhanced.linguistic,lock,attestations,sourceLoader,lookupStats:lookupStats.scan={}}));
const optimized=await run('frequency54_indexed',()=>refreshFrequency({linguistic:enhanced.linguistic,lock,attestations,sourceLoader,matchMode:'indexed',lookupStats:lookupStats.indexed={}}));
assert.deepEqual(optimized,stage53,'indexed frequency must preserve every proof, status, interval and receipt');
assert.equal(lock.sources.length,23);assert.ok(optimized.receipts.every(r=>r.availability==='verified'),'some approved source unavailable');
const {classifier,bindings,added,bridgeAdded,stats}=modelClassifier(enhanced,{optimized:true,extend:true});
const plain=modelClassifier(enhanced,{optimized:false,extend:true});
for(const b of bindings){
 assert.deepEqual(classifier.classify(b),plain.classifier.classify(b),'optimized path proof mismatch');
}
const comparisons=evaluateControls(controls,classifier);assert.ok(comparisons.cases.every(r=>r.models.hybrid===r.reference));
assert.deepEqual(comparisons,evaluateControls(controls,plain.classifier));
const modelAblation=modelClassifier(enhanced,{mode:'graph',optimized:true,extend:true});
const initial54=modelClassifier(enhanced,{optimized:true,extend:true,formationBridge:false});
const ms0=await run('modelSearch49',()=>discoverModels({classifier:base.classifier,bindings:base.bindings,proposals,sourceLock:lock,sourceLoader}));
const documentaryProposals=json('./model-reviews.json').additionalBranchProposals.map(r=>{
 const p=enhanced.plans.find(p=>p.form===r.element&&p.kind==='root');assert.ok(p);
 return {...r,elementId:p.elementId};
});
const ms1=await run('modelSearch54',()=>discoverModels({classifier,bindings,proposals,sourceLock:lock,sourceLoader,documentaryProposals}));
const docBase={plans:base.plans,rows:prepare(base),classifier:base.classifier,bindings:base.bindings,modelSearch:ms0,proposals};
const docNew={plans:enhanced.plans,rows:enhanced.linguistic,classifier,bindings,modelSearch:ms1,proposals};
const d0=await run('discovery49_scan',()=>discoverDiagnosticFamilies(docBase));
const d1=await run('discovery54_scan',()=>discoverDiagnosticFamilies(docNew));
const d2=await run('discovery54_indexed',()=>discoverOptimizedFamilies(docNew));
assert.deepEqual(d1,d2.discovery,'indexed discovery lost candidate or proof path');
const registry0=await run('registry49',()=>buildModelRegistry({decisions:old.decisions,classifier:base.classifier,bindings:base.bindings,sources:lock.sources,discoveries:ms0.summary}));
const registry53=await run('registry53',()=>buildModelRegistry({decisions:stage53.decisions,classifier:native.classifier,bindings:native.bindings,sources:lock.sources,discoveries:ms0.summary}));
const registryInitial54=await run('registry54_without_formation_bridge',()=>buildModelRegistry({decisions:optimized.decisions,classifier:initial54.classifier,bindings:initial54.bindings,sources:lock.sources,discoveries:ms1.summary}));
const graphRegistry=await run('registry54_graph_only',()=>buildModelRegistry({decisions:optimized.decisions,classifier:modelAblation.classifier,bindings:modelAblation.bindings,sources:lock.sources,discoveries:ms1.summary}));
const registry1=await run('registry54_hybrid',()=>buildModelRegistry({decisions:optimized.decisions,classifier,bindings,sources:lock.sources,discoveries:ms1.summary,previous:registry53}));
const registryPlain=buildModelRegistry({decisions:optimized.decisions,classifier:plain.classifier,bindings:plain.bindings,sources:lock.sources,discoveries:ms1.summary,previous:registry53});
assert.deepEqual(registry1,registryPlain);
const frontierOptions={inventoryComplete:d2.discovery.inventory.openVocabularyExhausted};
const registry=await run('frontier54_indexed',()=>protectOpenFrontier(registry1,optimized.decisions,frontierOptions));
assert.deepEqual(registry,await run('frontier54_exhaustive',()=>protectOpenFrontier(registry1,optimized.decisions,{...frontierOptions,mode:'exhaustive'})));
assert.deepEqual(registry0.preservedWorking,registry.preservedWorking);
const auditOf=(input,frequency,discovery,modelRegistry,name)=>{
 const index=partitionIndex({plans:input.plans,frequency,discovery,modelRegistry,sourceFingerprint:digest([config,lock,frequency.linguisticSHA256,modelRegistry.graph,name])});
 const audit=auditIndex(index,lock);return {index,audit};
};
const baseline=auditOf(base,old,d0,registry0,'baseline');
const candidate=auditOf(enhanced,optimized,d2.discovery,registry,'selected');
assert.deepEqual(baseline.index.working.map(r=>r.id).sort(),candidate.index.working.map(r=>r.id).sort());
const assignment=r=>new Map(r.models.flatMap(m=>m.readings.map(x=>[x.scope,m.id])));
const oldAssign=assignment(registry0),newAssign=assignment(registry);
for(const [id,m] of oldAssign)assert.equal(newAssign.get(id),m,'prior model lost or changed');
const count=(rows,fn)=>rows.reduce((o,r)=>(o[fn(r)]=(o[fn(r)]??0)+1,o),{});
const metric=(r,f,d)=>({working:r.preservedWorking.length,models:r.models.length,assigned:assignment(r).size,
 linguistic:f.decisions.filter(x=>x.linguisticStatus===STATUS.admissible).length,
 registeredAdmissible:f.decisions.filter(x=>x.linguisticStatus===STATUS.admissible&&x.scope.familyId).length,
 statuses:count(f.decisions,x=>x.status),frequency:count(f.decisions,x=>x.frequency?.status??'not_evaluated'),
 selected:r.samples.reduce((n,s)=>n+s.selection.length,0),provisional:r.samples.reduce((n,s)=>n+(s.observedSelection??s.selection).length,0),
 pendingModels:r.models.filter(m=>m.openCompetitors?.length).length,sourceReceipts:f.receipts.length,
 candidateBuckets:d.families.reduce((n,g)=>n+g.candidates.length,0),paths:d.families.reduce((n,g)=>n+g.paths.length,0)});
const bucketKeys=d=>new Set(d.families.flatMap(g=>g.candidates.map(c=>stable([g.elementId,c.language,c.lemma]))));
const beforeBuckets=bucketKeys(d0),afterBuckets=bucketKeys(d2.discovery);
const retrievalDelta={new:[...afterBuckets].filter(x=>!beforeBuckets.has(x)),lost:[...beforeBuckets].filter(x=>!afterBuckets.has(x))};
assert.equal(retrievalDelta.lost.length,0,'candidate regression');
const byScope=new Map(optimized.decisions.map(r=>[scopeKey(r.scope),r]));
const modelReviewsByScope=new Map(registry.reviews.map(r=>[r.scope,r]));
const coverageQueue=optimized.decisions.filter(r=>r.status!==STATUS.negative).map(r=>{
 const id=scopeKey(r.scope),m=newAssign.get(id),gaps=[];
 if(r.linguisticStatus!==STATUS.admissible)gaps.push('linguistic_evidence');
 if(!r.scope.familyId)gaps.push('unregistered_family');
 if(r.linguisticStatus===STATUS.admissible&&!r.lexicalHead)gaps.push('lexical_head');
 if(r.linguisticStatus===STATUS.admissible&&r.frequency?.status!=='confirmed')gaps.push('frequency_allocation');
 if(r.linguisticStatus===STATUS.admissible&&!m){
  const review=modelReviewsByScope.get(id);
  gaps.push(!review?'exact_model_scope_binding_missing':review.status==='ambiguous'?'ambiguous_derivational_model':
    review.alternatives?.every(p=>p.reason==='base_without_derivation')?'base_without_derivation':'incomplete_derivational_chain');
 }
 if(r.workingMembership&&!m)gaps.push('working_model_unknown');
 return {scope:r.scope,model:m??null,gaps,status:r.status,frequency:r.frequency?.status??null,sourceRows:r.sourceRows??[],reasons:r.reasons??[]};
}).filter(r=>r.gaps.length);
const rankChecks=[];
for(const s of registry1.samples){
 const rows=registry1.models.filter(m=>m.familyId===s.familyId&&m.language===s.language).map(m=>({id:m.id,members:m.working.map(k=>byScope.get(k))}));
 const a=rankBounded(rows,{mode:'exhaustive',affix:s.kind==='affix'}),b=rankBounded(rows,{mode:'bounded',completeInventory:false,affix:s.kind==='affix'});
 assert.deepEqual(a.possible,b.possible);assert.equal(b.stopped,false);
 rankChecks.push({family:s.familyId,language:s.language,kind:s.kind,possible:b.possible,stop:b.stopped,totalModels:b.totalModels});
}
// Same public evaluation protocol as 4.9; labels only scored after prediction.
const archived=gunzipSync(readFileSync(new URL('../evaluation-stage-3.4/results/development-details.jsonl.gz',import.meta.url))).toString().trim().split('\n').map(JSON.parse);
const refs=new Map(archived.filter(r=>r.tier==='targeted_review').map(r=>[r.id,r]));
const retrieved=new Map(d2.discovery.families.flatMap(g=>g.candidates.map(c=>[stable([g.elementId,c.language,c.lemma]),c])));
const cases=enhanced.review.cases.map(item=>{
 const scope=scopeKey(item.query),row=byScope.get(scope),prior=refs.get(item.id);
 assert.ok(row&&prior&&prior.label===item.reference);
 const c=retrieved.get(stable([item.query.elementId,item.language,item.lemma]));
 return {id:item.id,family:item.familyId,language:item.language,elementKind:row.elementKind,classes:item.classes,difficulty:item.difficulty,reference:item.reference,
  baselineCarrier:prior.carrier_found,baselineProof:prior.prediction,carrier:!!c,exactReadingRecovered:c?.scopes.some(q=>scopeKey(q)===scope)??false,
  decision:row.status===STATUS.negative?'rejected':row.linguisticStatus===STATUS.admissible?'confirmed':'unresolved',working:row.workingMembership,
  head:row.lexicalHead,model:newAssign.get(scope)??null,morphology:row.gates?.historicalMorphology??null,correspondence:row.correspondence?.status??null,
  linguisticSense:row.identity?.senseVerified===true&&row.identity?.gloss===item.sense,frequency:row.frequency?.status,reasons:row.reasons,componentPredictions:item.predictions};
});
const sourceQuality=optimized.receipts.map(r=>({...r}));
const frequencyDiagnostics=optimized.decisions.flatMap(r=>(r.frequency?.observations??[]).map(o=>({
 scope:scopeKey(r.scope),language:r.scope.language,sourceId:o.sourceId,status:o.status,
 literalExactPositive:o.matches?.some(m=>m.match==='exact'&&m.ipm>0)??false,
 literalFoldedPositive:o.matches?.some(m=>m.ipm>0)??false,reviewedPositive:o.ipm[0]>0,
 caseOrDiacriticOnly:o.matches?.some(m=>m.ipm>0)===true&&!o.matches?.some(m=>m.match==='exact'&&m.ipm>0),
 duplicateExactRows:(o.matches??[]).filter(m=>m.match==='exact').length>1
})));
const summariseFrequency=rows=>({observations:rows.length,exactPositive:rows.filter(r=>r.literalExactPositive).length,
 foldedPositive:rows.filter(r=>r.literalFoldedPositive).length,verifiedPositive:rows.filter(r=>r.reviewedPositive).length,
 unsupportedExact:rows.filter(r=>r.literalExactPositive&&!r.reviewedPositive).length,
 unsupportedFolded:rows.filter(r=>r.literalFoldedPositive&&!r.reviewedPositive).length,
 caseOrDiacriticOnly:rows.filter(r=>r.caseOrDiacriticOnly).length,duplicateExactRows:rows.filter(r=>r.duplicateExactRows).length,statuses:count(rows,r=>r.status)});
const freqSummary={overall:summariseFrequency(frequencyDiagnostics),byLanguage:Object.fromEntries(['en','de','fr','es','it','ru'].map(l=>[l,summariseFrequency(frequencyDiagnostics.filter(r=>r.language===l))])),
 bySource:Object.fromEntries(lock.sources.map(s=>[s.id,summariseFrequency(frequencyDiagnostics.filter(r=>r.sourceId===s.id))]))};
const report={schema:'stage54-integrated-experiment/1',base:config.base,config,baseline:metric(registry0,old,d0),stage53:metric(registry53,stage53,d0),
 withoutFormationBridge:metric(registryInitial54,optimized,d2.discovery),graphOnly:metric(graphRegistry,optimized,d2.discovery),hybrid:metric(registry1,optimized,d2.discovery),selected:metric(registry,optimized,d2.discovery),
 auditBefore:baseline.audit,auditAfter:candidate.audit,modelControls:comparisons,sourceQuality,freqSummary,frequencyEquivalence:true,modelPathEquivalence:true,
 candidateEquivalence:true,oldModelAssignmentsPreserved:oldAssign.size,additionalModelAssignments:[...newAssign].filter(([id])=>!oldAssign.has(id)),
 newReviewBindings:added,documentaryFormationBridge:bridgeAdded,searchStats:d2.searchStats,lookupStats,cacheStats:cache.stats,classifierStats:stats,retrievalDelta,
 rankChecks,coverageQueue,queueByGap:count(coverageQueue.flatMap(r=>r.gaps),x=>x),independentTestUsed:false,validationTuning:false,productionChanged:false};
atomic(join(dir,'report.json'),report);
atomic(join(dir,'index.json'),candidate.index);
atomic(join(dir,'baseline-index.json'),baseline.index);
atomic(join(dir,'frequency.json'),{decisions:optimized.decisions,receipts:optimized.receipts,lock:lock.sources});
atomic(join(dir,'discovery.json'),d2.discovery);
atomic(join(dir,'model-search.json'),ms1);
atomic(join(dir,'frequency-diagnostics.json'),frequencyDiagnostics);
atomic(join(dir,'controls.json'),oracleTrace());
atomic(join(dir,'evaluation-input.json'),{production:json('../../audit/associative-index-stage-4.9/summary.json').baseline,scope:'stage54 documentary development replay',rows:cases,correspondenceControls:enhanced.review.controls,models:comparisons,
 discovery:{...d2.discovery.inventory,candidateBuckets:report.selected.candidateBuckets,modelSearch:ms1.summary}});
atomic(join(dir,'experimental-index.json'),{payload:candidate.index});
atomic(join(dir,'source-lock.json'),{approvedSources:lock.sources});
writeFileSync(join(dir,'performance.json'),JSON.stringify({timings,cache:cache.stats,lookupStats,modelStats:stats,indexBytes:statSync(join(dir,'index.json')).size,reportBytes:statSync(join(dir,'report.json')).size,discoveryBytes:statSync(join(dir,'discovery.json')).size,maxRSSKiB:process.resourceUsage().maxRSS})+'\n');
console.log(JSON.stringify({...report,coverageQueue:undefined,modelControls:comparisons.overall,sourceQuality:undefined,rankChecks:undefined,retrievalDelta:{new:retrievalDelta.new.length,lost:retrievalDelta.lost.length}}));
