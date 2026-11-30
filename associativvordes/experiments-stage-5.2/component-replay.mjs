// Real open-development comparisons; no held-out labels or production writes.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {batchSearch,prunedPaths} from './search.mjs';
import {compileGraph} from '../historical-analysis-stage-4.3/graph.mjs';
import {createRootClassifier} from '../root-selection-stage-4.1/classifier.mjs';
import {formalCandidates,approximateLimit,letters} from '../national-correspondence-stage-4.4/search.mjs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {nativeRecords} from '../semantic-stage-4.6/native.mjs';
import {scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {atomic,score} from '../experiments-stage-5.1/experiment.mjs';

const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
const jsonl=p=>readFileSync(p,'utf8').trim().split('\n').map(JSON.parse);
const counts=rows=>Object.fromEntries([...new Set(rows)].sort().map(k=>[k,rows.filter(x=>x===k).length]));
const sha=x=>createHash('sha256').update(x).digest('hex');
const now=()=>Number(process.hrtime.bigint())/1e6;
const langs=['en','de','fr','es','it','ru'];
const nfc=s=>s.normalize('NFC');
const pairKey=(a,b)=>JSON.stringify([a,b]);
const familyKeys=(p)=>[p.familyId,p.elementId,p.form,p.kind];

async function main(){
 const [projection,annotations,out]=process.argv.slice(2);
 assert.ok(projection&&annotations&&out);
 assert.equal(JSON.parse(readFileSync(join(projection,'projection.json'))).split,'development');
 const input=await collectInputs(),{plans,linguistic,review,bindings,classifier}=input;
 const sources={};
 for(const p of [join(projection,'SHA256SUMS.json'),join(annotations,'SHA256SUMS.json')])sources[p.split('/').slice(-2).join('/')]=sha(readFileSync(p));
 assert.equal(sources['development/SHA256SUMS.json'],'7acf0962bc9057937a30f6c686597b492fcb6b6dded9023f48c39f3f455c20c4');
 assert.equal(sources['stage32/SHA256SUMS.json'],'5cbf269927dba79b1034f49b809d4cfc9d5e2c1c06f33f2ef14e84c4bf41b59e');
 // The stage 5.1 restore script checks every input file before this invocation.
 const lexemes=jsonl(join(projection,'lexemes.jsonl')), dev=jsonl(join(annotations,'reviewed.jsonl')),
   probability=jsonl(join(annotations,'probability-source-decisions.jsonl'));
 assert.ok([...dev,...probability].every(r=>r.split==='development'&&r.gold_release===false));
 const wordSets=new Map(langs.map(l=>[l,new Set()]));
 for(const r of lexemes)if(wordSets.has(r.language)&&r.lemma_candidate)wordSets.get(r.language).add(nfc(r.lemma_candidate));
 for(const r of [...dev,...probability])wordSets.get(r.language).add(nfc(r.lemma));
 const words=new Map([...wordSets].map(([l,s])=>[l,[...s].sort()]));
 const states=[];
 for(const p of plans)for(const l of langs){
  for(const mode of ['exact','approximate']){
   if(mode==='approximate'&&approximateLimit(letters(p.form).length)===null)continue;
   states.push({id:JSON.stringify([p.elementId,l,p.form,mode]),element:p.elementId,language:l,form:p.form,mode,kind:'normative'});
  }
 }
 const knownForms=new Set(states.map(x=>x.id));
 for(const r of linguistic){
  const s=r.scope;
  if(r.correspondence?.status!=='confirmed'||!r.correspondence.decisions?.some(d=>d.status==='confirmed'&&d.checks?.localizable&&(d.surface??d.nationalForm)===s.nationalForm)||!/^\p{L}[\p{L}\p{M}]*$/u.test(s.nationalForm))continue;
  const id=JSON.stringify([s.elementId,s.language,s.nationalForm,'exact']);
  if(!knownForms.has(id)){states.push({id,element:s.elementId,language:s.language,form:s.nationalForm,mode:'exact',kind:'reviewed_allomorph'});knownForms.add(id)}
 }
 let t=now();const brute=batchSearch(states,words,{indexed:false});const bruteMs=now()-t;
 t=now();const indexed=batchSearch(states,words);const indexedMs=now()-t;
 assert.deepEqual(indexed.results,brute.results);
 const matcher={states:states.length,wordsByLanguage:Object.fromEntries([...words].map(([l,s])=>[l,s.length])),
  naiveChecks:brute.checks,indexedChecks:indexed.checks,matchedStateWordPairs:Object.values(indexed.results).reduce((n,r)=>n+r.length,0),
  fingerprint:sha(JSON.stringify(indexed.results)),sameAllWindows:true};
 const families=new Map(plans.filter(p=>p.familyId).map(p=>[p.familyId,p.elementId]));
 const channelMatches=new Map();
 for(const s of states)for(const hit of indexed.results[s.id]){
  const k=JSON.stringify([s.element,s.language,hit.word]);const v=channelMatches.get(k)??new Set();
  v.add(s.kind==='reviewed_allomorph'?'allomorph':s.mode);channelMatches.set(k,v);
 }
 const channelRows=[...dev,...probability].filter(r=>families.has(r.family_id)).map(r=>{
  const c=channelMatches.get(JSON.stringify([families.get(r.family_id),r.language,nfc(r.lemma)]))??new Set();
  return {id:r.id,family:r.family_id,language:r.language,classes:r.classes??r.error_classes??[],reference:r.membership_status,
   tier:dev.includes(r)?'targeted_review':'probability_reviewed',
   predictions:Object.fromEntries(['exact','approximate','allomorph','formal_union','all_union'].map(k=>[k,
    (k==='formal_union'?c.has('exact')||c.has('approximate'):k==='all_union'?c.size>0:c.has(k))?'positive':'unknown']))};
 });
 const searchMetrics=Object.fromEntries(['targeted_review','probability_reviewed'].map(tier=>[tier,Object.fromEntries(['exact','approximate','allomorph','formal_union','all_union'].map(m=>[m,score(channelRows.filter(r=>r.tier===tier),m,'candidate')]))]));
 const catalogue=read('../root-selection-stage-4.1/catalogue.json'),classify=createRootClassifier(catalogue);
 const rootRows=read('../root-selection-stage-4.1/controls.json').rows.map(c=>{
  const result=classify({kind:c.kind,form:c.form});
  const naive=c.kind==='word'?c.form.toLowerCase().replace(/[aei]r$/u,''):c.kind==='normative_root'?c.form.replace(/-$/u,''):null;
  const expected=c.normativeForm??null;
  return {id:c.id,kind:c.kind,frame:c.frame,form:c.form,expected,expectedType:c.lexicalType??null,
   expectedStatus:c.status??null,naive,documentary:result.normativeForm,lexicalType:result.lexicalType,
   status:result.status,reason:result.reason,screens:result.screens??null,
   sourceId:result.sourceWord?.id??null,evidence:result.evidence.map(e=>e.id)};
 });
 for(const r of rootRows){
  if(r.expected!==null)assert.equal(r.documentary,r.expected,r.id);
  if(r.expectedType!==null)assert.equal(r.lexicalType,r.expectedType,r.id);
  if(r.expectedStatus!==null)assert.equal(r.status,r.expectedStatus,r.id);
 }
 const roots={controls:rootRows,knownForm:rootRows.filter(r=>r.expected!==null).length,
  naiveCorrect:rootRows.filter(r=>r.expected!==null&&r.expected===r.naive).length,
  reviewedCorrect:rootRows.filter(r=>r.expected!==null&&r.expected===r.documentary).length,
  knownType:rootRows.filter(r=>r.expectedType!==null).length,
  correctType:rootRows.filter(r=>r.expectedType!==null&&r.expectedType===r.lexicalType).length,
  catalogueWords:catalogue.entries.length,routeStates:counts(plans.map(p=>p.policy.state)),
  unresolvedPlans:plans.filter(p=>p.policy.state==='retained_catalogue_type_pending').map(familyKeys)};
 const graph=compileGraph(read('../historical-analysis-stage-4.3/reviewed-graph.json')),fast=prunedPaths(graph);
 const nodes=graph.snapshot().nodes,queries=nodes.flatMap(a=>nodes.filter(b=>b.id!==a.id).map(b=>({from:a.id,to:b.id})));
 t=now();const original=queries.map(q=>graph.paths(q));const originalMs=now()-t;
 t=now();const improved=queries.map(q=>fast(q));const improvedMs=now()-t;
 const withoutExplore=({explored,...r})=>r;
 assert.deepEqual(improved.map(withoutExplore),original.map(withoutExplore));
 const actualGraph=prunedPaths(classifier.graph);
 for(const b of bindings)for(const {anchor,target} of b.routes)if(anchor!==target)assert.deepEqual(withoutExplore(actualGraph({from:anchor,to:target})),withoutExplore(classifier.graph.paths({from:anchor,to:target})));
 const graphResult={nodes:nodes.length,edges:graph.relations().length,eligibleEdges:graph.relations().filter(e=>e.pathEligible).length,
  queries:queries.length,positivePaths:original.filter(r=>r.paths.length).length,pathCount:original.reduce((n,r)=>n+r.paths.length,0),
  originalExplored:original.reduce((n,r)=>n+r.explored,0),prunedExplored:improved.reduce((n,r)=>n+r.explored,0),
  equivalent:true,bindingsChecked:bindings.length,proofFingerprint:sha(JSON.stringify(improved.map(withoutExplore)))};
 // Source-native article and sense slot identity vs lossy spelling keys.
 const native=nativeRecords().rows;
 const nativeArticle=r=>JSON.stringify([r.edition,r.archiveSHA256,r.revision,r.language,r.line]);
 const nativeSense=r=>JSON.stringify([nativeArticle(r),r.slot]);
 const grouped=new Map();
 for(const r of native){
  const k=JSON.stringify([r.language,nfc(r.lemma).toLowerCase()]);
  const set=grouped.get(k)??new Set();set.add(nativeSense(r));grouped.set(k,set);
 }
 const collisions=[...grouped].filter(([,v])=>v.size>1).map(([k,v])=>({spelling:JSON.parse(k),sourceSenseIds:[...v].sort()}));
 const identities={observations:native.length,articles:new Set(native.map(nativeArticle)).size,
  sourceSenseSlots:new Set(native.map(nativeSense)).size,foldedSpellingKeys:grouped.size,
  collisionGroups:collisions,byLanguage:Object.fromEntries(langs.map(l=>[l,{observations:native.filter(r=>r.language===l).length,sourceSenseSlots:new Set(native.filter(r=>r.language===l).map(nativeSense)).size,collisions:collisions.filter(r=>r.spelling[0]===l).length}])),
  earlierPairControls:read('../lexical-identity-stage-4.2/results.json').comparison,
  crossSourceIdentityPrecision:null,lexicalHeadCoverage:linguistic.filter(r=>r.lexicalHead).length};
 const byScope=new Map(linguistic.map(r=>[scopeKey(r.scope),r]));
 const planById=new Map(plans.map(p=>[p.elementId,p]));
 const correspondenceRows=review.controls.map(c=>{
  const r=byScope.get(scopeKey(c.scope)),p=planById.get(c.scope.elementId);
  assert.ok(r&&p);
  const hits=formalCandidates(p.form,c.scope.lemma,c.scope.language);
  const checks=r.correspondence?.decisions?.filter(d=>d.status==='confirmed').map(d=>d.checks)??[];
  const required=['locality','structuralPreservation','morphology','localizable'];
  const four=checks.some(d=>required.every(k=>d[k]===true));
  return {id:c.id,scope:c.scope,kind:p.kind,reference:c.expectedCorrespondence,
   result:c.correspondence,formal:hits.length>0,exact:hits.some(h=>h.distance===0),
   historical:!!r.etymologicalPaths?.length,fourCriteria:four,checks,working:r.workingMembership,
   evidence:r.correspondence?.decisions?.map(d=>({id:d.id,sourceRefs:d.sourceRefs,status:d.status,reason:d.reason}))??[]};
 });
 const certain=correspondenceRows.filter(r=>['confirmed','deformed','accidental','different_branch','rejected'].includes(r.reference));
 const stats=rs=>({count:rs.length,positive:rs.filter(r=>r.reference==='confirmed').length,
  confirmed:rs.filter(r=>r.reference==='confirmed'&&r.result==='confirmed').length,
  falseAdmission:rs.filter(r=>r.reference!=='confirmed'&&r.result==='confirmed').length,
  exactVerdict:rs.filter(r=>r.result===r.reference).length,
  formalPositive:rs.filter(r=>r.reference==='confirmed'&&r.formal).length,
  deformationAccepted:rs.filter(r=>r.reference==='deformed'&&r.result==='confirmed').length});
 const correspondences={rows:correspondenceRows,known:stats(certain),byLanguage:Object.fromEntries(langs.map(l=>[l,stats(certain.filter(r=>r.scope.language===l))])),
  byKind:Object.fromEntries(['root','preposition','affix'].map(k=>[k,stats(certain.filter(r=>r.kind===k))]))};
 assert.equal(correspondences.known.deformationAccepted,0);
 const report={schema:'interal-stage52-component-experiments/1',scope:'open development, fixed sources, no scientific release',sources,
  matcher,searchMetrics,channelRows,roots,graph:graphResult,identity:identities,correspondences,
  decisions:['retain normative thresholds and scope-specific proof gates','batch prefilter equivalent on tested finite words','reverse reachability pruning equivalent on complete tested graph','no automatic native sense merges or lexical head inference'],
  independentTestUsed:false,productionChanged:false};
 atomic(out,report);
 writeFileSync(out+'.performance.json',JSON.stringify({bruteMs,indexedMs,originalMs,improvedMs,maxRSSKiB:process.resourceUsage().maxRSS})+'\n');
 console.log(JSON.stringify({matcher,searchMetrics,roots:{...roots,controls:undefined,unresolvedPlans:undefined},graph:graphResult,identity:{...identities,collisionGroups:identities.collisionGroups.length},correspondences:correspondences.known},null,2));
}
await main();
