import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {collectInputs,readJson,local} from '../integration-stage-4.9/inputs.mjs';
import {scopeKey,STATUS,createMembershipEngine} from '../semantic-stage-4.6/engine.mjs';
import {associationRequest,associationScore} from '../semantic-stage-4.6/association.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {createRegistry} from '../national-correspondence-stage-4.4/registry.mjs';
import {refreshFrequency} from '../frequency-stage-4.7/refresh.mjs';
import {readSourceLock} from '../frequency-stage-4.7/sources.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';
import {compileScopedGraph} from './scoped-graph.mjs';
import {reviewCompiler} from './review-overlay.mjs';
const json=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
const manifest=json('./pending-reviews.json'), historical=json('../historical-analysis-stage-4.3/reviewed-graph.json');
const archived=json('../national-correspondence-stage-4.4/review-data.json');
export function extendPending(inputs,reviews=manifest.reviews){
 const plans=new Map(inputs.plans.map(p=>[p.elementId,p])), replacements=new Map(), transitions=[];
 for(const review of reviews){
  const found=inputs.linguistic.filter(r=>r.sourceRows?.some(s=>s.id===review.reference&&s.kind==='original-4.4'));
  assert.equal(found.length,1);const before=found[0],q=before.scope;
  assert.equal(before.status,STATUS.unknown);
  for(const key of ['familyId','elementId','language','lemma','nationalForm'])assert.equal(q[key],review[key]);
  const old=archived.rows.find(r=>r.id===review.reference);assert.ok(old);
  assert.equal(old.gloss,review.gloss);assert.equal(old.reviewState,'incomplete');
  assert.equal(old.lemma,q.lemma);assert.equal(old.nationalForm,q.nationalForm);assert.equal(old.elementId,q.elementId);
  const plan=plans.get(q.elementId);assert.equal(plan.form,review.form);assert.equal(plan.meaning,review.targetGloss);
  assert.equal(plan.kind,'root');assert.notEqual(plan.policy.state,'blocked_by_lexical_type');
  const scope=scopeKey(q), ids=review.sources.map(s=>s.id);
  const evidence=review.sources.map(s=>({id:s.id,scope,source:s.name,revision:s.version,locator:s.locator,url:s.url,fact:s.summary,factSHA256:digest(s.summary),lineage:s.lineage,authority:'reviewed_documentary_summary',accessed:s.accessed}));
  const row={...q,id:'s53-review:'+review.reference,gloss:review.gloss,identityScoped:true,
   operations:review.operations,history:review.history,routeType:review.routeType,routeEvidence:ids,
   morphology:ids,candidateEvidence:ids,parts:review.parts,span:review.span,boundaryMode:'localized_correspondence'};
  const registry=createRegistry({version:'stage53-completion-review/1',elements:[{id:q.elementId,form:review.form,kind:'root'}],sources:review.sources,rows:[row],exceptions:[]},historical);
  const t=row.id+':t',h=row.id+':h',s=row.id+':s';
  const doc={schema:'stage53-exact-review/1',sources:evidence,nodes:[{id:t,scope,kind:'target',language:'interal',gloss:review.targetGloss},
   {id:h,scope,kind:'historical_sense',language:q.language,gloss:review.intermediate},
   {id:s,scope,kind:'national_sense',language:q.language,lexemeId:q.lexemeId,senseId:q.senseId,gloss:review.gloss}],
   edges:review.steps.map((step,i)=>({id:row.id+':edge:'+i,scope,from:i===0?t:h,to:i===0?h:s,type:step.type,status:'proven',direction:'base_to_result',evidence:ids,explanation:step.explanation,review:{method:'documentary_reading_review',reviewer:'stage5.3 supplementary review',rationale:step.explanation}})),contrasts:[]};
  const graph=compileScopedGraph(doc,{conflicts:'scope'});
  const identity={...q,exists:true,senseVerified:true,gloss:review.gloss,sources:evidence,
   heads:[],identityScope:'archived_documentary_reading_only',priorEditorialReference:review.reference,canonicalAliasCreated:false};
  const engine=createMembershipEngine({identityLookup:x=>scopeKey(x)===scope&&x.lemma===q.lemma?identity:null,
    correspondenceLookup:x=>{const d=registry.get(x);return {...d,decisions:[d]}},semanticGraph:graph});
  const result=engine.evaluate(q);
  assert.equal(result.linguisticStatus,STATUS.admissible);
  assert.equal(result.workingMembership,false);
  assert.equal(result.lexicalHead,null);
  assert.equal(result.semantic.proofEdges.length,review.steps.length);
  assert.ok(Object.values(result.gates).every(Boolean));
  const after={...result,elementKind:before.elementKind,sourceRows:before.sourceRows,association:before.association,
    pendingHeadProposal:{...review.headProposal,evidence},reviewHistory:[{supersedesStatus:before.status,priorDecisionSHA256:digest(before),priorDecision:before,sourceIds:ids,reason:'specific archived reading now has documentary support; no native identity alias'}]};
  assert.ok(!replacements.has(scope));replacements.set(scope,after);transitions.push({scope,reference:review.reference,before,after});
 }
 return {linguistic:inputs.linguistic.map(r=>replacements.get(scopeKey(r.scope))??r),transitions};
}
export function attachAssociationRequests(rows,plans){
 const byElement=new Map(plans.map(p=>[p.elementId,p]));let added=0;
 const decisions=rows.map(r=>{
  if(r.linguisticStatus!==STATUS.admissible||r.association?.request)return r;
  const p=byElement.get(r.scope.elementId);assert.ok(p&&r.identity?.senseVerified);
  const req=associationRequest(r.scope,{form:p.form,targetMeaning:p.meaning,gloss:r.identity.gloss,swow:{status:'unavailable',forward:null,reverse:null}});
  added++;return {...r,association:associationScore(req)};
 });
 return {decisions,added};
}
export function arithmeticAudit(){
 const q={familyId:'fixture:family',elementId:'fixture:element',language:'en',lexemeId:'fixture:l',senseId:'fixture:s',nationalForm:'fixture',lemma:'fixture'};
 const request=associationRequest(q,{form:'fixture',targetMeaning:'fixture target',gloss:'fixture gloss',swow:{status:'unavailable',forward:null,reverse:null}});
 const response=(role,Di,Pr,Sh)=>({role,model:role==='primary'?'Qwen-fixture':'DeepSeek-fixture',revision:'fixture',parameters:{},prompt:'fixture same prompt',requestSHA256:digest(request),primaryResponseProvided:false,rawResponse:JSON.stringify({Di,Pr,Sh,rationale:'arithmetic fixture only'})});
 let checked=0;
 for(let a=0;a<=100;a++)for(let b=0;b<=100;b++){
  const primary=response('primary',a,100-a,b),reviewer=response('reviewer',b,a,100-b);
  for(const interval of [[0,0],[0,100],[20,80],[60,60],[100,100]]){
   const f={interval,nominal:(interval[0]+interval[1])/2},x=associationScore(request,{primary,reviewer,frequency:f});
   assert.equal(x.nominalA,a);assert.equal(x.nominalP,a*f.nominal/100);assert.deepEqual(x.A,[Math.min(a,b),Math.max(a,b)]);
   assert.deepEqual(x.P,[interval[0]*Math.min(a,b)/100,interval[1]*Math.max(a,b)/100]);
   assert.equal(x.affectsMembership,false);assert.equal(x.empiricallyCalibrated,false);checked++;
  }
 }
 for(const reviewer of [null,{...response('reviewer',80,0,0),primaryResponseProvided:true},{...response('reviewer',80,0,0),requestSHA256:'wrong'}]){
  const x=associationScore(request,{primary:response('primary',75,0,100),reviewer,frequency:{interval:[40,60],nominal:50}});
  assert.deepEqual(x.A,[0,100]);assert.deepEqual(x.P,[0,60]);assert.equal(x.automaticCalculationAcceptance,false);
 }
 return {checked,modelResponseFixturesOnly:true,formula:'A=Di; P=F*A/100',empiricalAccuracy:null,disagreementIntervalIsConfidenceInterval:false};
}
export async function run(out){
 const input=await collectInputs({graphCompiler:reviewCompiler(json('./source-reviews.json').reviews)});
 const {linguistic,transitions}=extendPending(input);
 const {decisions,added}=attachAssociationRequests(linguistic,input.plans);
 const lock=await readSourceLock(),attestations=await readJson(local('../frequency-stage-4.7/attestations.json'));
 const before=await refreshFrequency({linguistic:input.linguistic,lock,attestations}),after=await refreshFrequency({linguistic:decisions,lock,attestations});
 const work=x=>x.decisions.filter(r=>r.workingMembership).map(r=>scopeKey(r.scope));
 assert.deepEqual(work(before),work(after));assert.deepEqual(before.decisions.map(r=>scopeKey(r.scope)),after.decisions.map(r=>scopeKey(r.scope)));
 const changedScopes=new Set(transitions.map(t=>t.scope));
 const changes=after.decisions.flatMap((r,i)=>r.status!==before.decisions[i].status||r.linguisticStatus!==before.decisions[i].linguisticStatus?[{before:before.decisions[i],after:r}]:[]);
 assert.deepEqual(new Set(changes.map(r=>scopeKey(r.after.scope))),changedScopes);
 for(const r of after.decisions.filter(r=>r.linguisticStatus===STATUS.admissible)){
  assert.ok(r.association?.request);assert.deepEqual(r.association.A,[0,100]);assert.equal(r.association.affectsMembership,false);
  assert.equal(r.association.reviewComplete,false);
 }
 const count=x=>x.reduce((o,r)=>(o[r.status]=(o[r.status]??0)+1,o),{});
 const report={schema:'stage53-completion/1',before:count(before.decisions),after:count(after.decisions),changes,
  unresolved:after.decisions.filter(r=>r.status===STATUS.unknown||r.status===STATUS.conflict).map(r=>({scope:r.scope,reasons:r.reasons,sources:r.sources??[],reference:r.sourceRows??[]})),
  unresolvedRechecks:manifest.unresolvedRechecks,workingBefore:work(before).length,workingAfter:work(after).length,approvedFrequencySources:lock.sources.length,
  A:{newRequests:added,admissibleRequests:after.decisions.filter(r=>r.linguisticStatus===STATUS.admissible&&r.association?.request).length,actualIndependentScores:0,arithmetic:arithmeticAudit()},
  allPriorDecisionsRetained:true,independentTestUsed:false,productionChanged:false};
 atomic(out,report);console.log(JSON.stringify({before:report.before,after:report.after,changes:changes.map(r=>({lemma:r.after.scope.lemma,status:r.after.status,frequency:r.after.frequency?.status})),working:report.workingAfter,A:report.A,remaining:report.unresolved.length}));
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url)await run(process.argv[2]);
