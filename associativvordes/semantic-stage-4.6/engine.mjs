import assert from "node:assert/strict";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
export const LANGS=Object.freeze(["en","de","fr","es","it","ru"]);
export const TYPES=Object.freeze(["retention","specialization","generalization","metaphor","metonymy","functional_change","historical_change","derivational_meaning"]);
export const STATUS=Object.freeze({admissible:"linguistically_admissible",working:"confirmed_working_membership",negative:"proven_negative_membership",unknown:"undetermined_membership",conflict:"contradictory_evidence",noFrequency:"linguistically_admissible_frequency_unconfirmed"});
const nonempty=x=>typeof x==="string"&&x.trim().length>0;
const sorted=a=>[...a].sort((a,b)=>a<b?-1:a>b?1:0);
export const scopeKey=q=>stable([q.familyId??null,q.unregisteredScopeId??null,q.elementId,q.language,q.lexemeId,q.senseId,q.nationalForm]);
const verifiedScope=q=>(nonempty(q.familyId)||q.familyId===null&&nonempty(q.unregisteredScopeId))&&["elementId","lexemeId","senseId","nationalForm","lemma"].every(k=>nonempty(q[k]))&&LANGS.includes(q.language);
const rejectStates=new Set(["deformed","accidental","different_branch","rejected"]);
function index(rows,label){const m=new Map();for(const r of rows){assert.ok(nonempty(r.id)&&!m.has(r.id),"duplicate/invalid "+label);m.set(r.id,r)}return m}
function evidenceCheck(ids,source,scope){assert.ok(Array.isArray(ids)&&ids.length&&new Set(ids).size===ids.length);return ids.map(id=>{const s=source.get(id);assert.ok(s&&s.scope===scope,"foreign/missing evidence");return s})}
const reviewed=(r,s)=>r.review?.method==="documentary_reading_review"&&nonempty(r.review.reviewer)&&nonempty(r.review.rationale)&&s.length>0&&s.every(x=>x.authority==="reviewed_documentary_summary"||x.authority==="verified_documentary_record");
// Trusted, reviewed input only. Stage 4.5 source claims and model proposals
// are retained as hypotheses, never silently elevated to proof edges.
export function compileSemanticGraph(document){
 const doc=structuredClone(document),nodes=index(doc.nodes,"node"),sources=index(doc.sources,"source"),edges=index(doc.edges,"edge"),contrasts=index(doc.contrasts??[],"contrast");
 for(const n of nodes.values()){assert.ok(nonempty(n.scope)&&nonempty(n.gloss)&&["target","historical_sense","national_sense"].includes(n.kind)&&nonempty(n.language));if(n.kind==="national_sense")assert.ok(nonempty(n.lexemeId)&&nonempty(n.senseId))}
 for(const s of sources.values()){assert.ok(nonempty(s.scope)&&nonempty(s.source)&&nonempty(s.revision)&&nonempty(s.locator)&&nonempty(s.fact)&&["reviewed_documentary_summary","verified_documentary_record","source_claim","model_proposal"].includes(s.authority));assert.equal(s.factSHA256,digest(s.fact));if(s.authority==="verified_documentary_record")assert.match(s.rawSHA256,/^[a-f0-9]{64}$/)}
 const active=new Map(),reverse=new Map(),claims=[],conflictScopes=new Set(),negativeKeys=new Set();
 for(const e of edges.values()){
  const a=nodes.get(e.from),b=nodes.get(e.to);assert.ok(a&&b&&a.id!==b.id&&a.scope===b.scope&&a.scope===e.scope&&TYPES.includes(e.type));
  assert.ok(["proven","proposed","unknown","contradictory"].includes(e.status)&&["base_to_result","unknown"].includes(e.direction));
  const refs=evidenceCheck(e.evidence,sources,e.scope);
  if(e.status==="proven"||e.status==="contradictory")assert.ok(reviewed(e,refs),"documentary review required");
  if(e.status==="proven"){assert.equal(e.direction,"base_to_result");assert.ok(nonempty(e.explanation))}
  if(e.status==="contradictory"){negativeKeys.add(stable([e.from,e.to,e.type]));conflictScopes.add(e.scope)}
 }
 for(const e of edges.values()){
  if(e.status!=="proven"||negativeKeys.has(stable([e.from,e.to,e.type]))){claims.push(e);continue}
  const out=active.get(e.from)??[];out.push(e);active.set(e.from,out);const back=reverse.get(e.to)??[];back.push(e);reverse.set(e.to,back);
 }
 for(const c of contrasts.values()){
  assert.ok(nodes.get(c.target)?.scope===c.scope&&nodes.get(c.sense)?.scope===c.scope&&["proven","proposed"].includes(c.status));
  const refs=evidenceCheck(c.evidence,sources,c.scope);
  if(c.status==="proven")assert.ok(reviewed(c,refs)&&nonempty(c.explanation),"contrast must have documentary support");
 }
 const cache=new Map(),byScope=new Map();
 for(const n of nodes.values()){const a=byScope.get(n.scope)??[];a.push(n);byScope.set(n.scope,a)}
 function reachable(start,graph,back=false){const found=new Set([start]),queue=[start];for(let i=0;i<queue.length;i++)for(const e of graph.get(queue[i])??[]){const to=back?e.from:e.to;if(!found.has(to)){found.add(to);queue.push(to)}}return found}
 function query(q){
  assert.ok(verifiedScope(q));const scope=scopeKey(q);if(cache.has(scope))return structuredClone(cache.get(scope));
  const local=byScope.get(scope)??[],targets=local.filter(n=>n.kind==="target"),readings=local.filter(n=>n.kind==="national_sense"&&n.language===q.language&&n.lexemeId===q.lexemeId&&n.senseId===q.senseId);
  let result={status:"unresolved",scope,paths:[],proofEdges:[],nodes:[],evidence:[],alternatives:claims.filter(e=>e.scope===scope),contrasts:[],exhaustive:true,establishesMembership:false};
  if(targets.length===1&&readings.length===1){
   const t=targets[0],r=readings[0],forward=reachable(t.id,active),back=reachable(r.id,reverse,true);
   const proof=[...edges.values()].filter(e=>e.status==="proven"&&!negativeKeys.has(stable([e.from,e.to,e.type]))&&forward.has(e.from)&&back.has(e.to));
   const negative=[...contrasts.values()].filter(c=>c.scope===scope&&c.target===t.id&&c.sense===r.id&&c.status==="proven");
   const connected=forward.has(r.id),conflict=conflictScopes.has(scope)||connected&&negative.length>0;
   // One shortest witness plus the entire finite route subgraph, preserving
   // alternative edges and cycles without arbitrary maximum depth.
   const queue=[t.id],seen=new Set(queue),parent=new Map();
   for(let i=0;i<queue.length&&!seen.has(r.id);i++)for(const e of active.get(queue[i])??[]){if(!seen.has(e.to)){seen.add(e.to);parent.set(e.to,e);queue.push(e.to)}}
   const witness=[];if(connected)for(let n=r.id;n!==t.id;){const e=parent.get(n);assert.ok(e);witness.unshift(e.id);n=e.from}
   result={...result,status:conflict?"contradictory":connected?"documented_path":negative.length?"documented_contrast":"unresolved",paths:connected?[{from:t.id,to:r.id,steps:witness}]:[],proofEdges:proof,nodes:local,evidence:sorted(new Set([...proof,...negative].flatMap(e=>e.evidence))).map(id=>sources.get(id)),contrasts:negative};
  }
  cache.set(scope,result);return structuredClone(result);
 }
 return {query,fingerprint:digest(doc),snapshot:()=>structuredClone(doc)};
}
const lookupProof=g=>g?.decisions?.filter(d=>d.status==="confirmed"&&d.checks?.locality===true&&d.checks?.structuralPreservation===true&&d.checks?.morphology===true&&d.checks?.localizable===true&&(d.kind===undefined||d.kind==="root"||d.checks.functional===true))??[];
const exact=(a,b)=>a&&b&&["elementId","language","lexemeId","senseId","nationalForm","lemma"].every(k=>a[k]===b[k]);
export const INDEX_POLICY_20261202="owner-2026-12-02-index";
export function createMembershipEngine({identityLookup,correspondenceLookup,semanticGraph,frequencyLookup,membershipPolicy="stage46-legacy"}){
 assert.ok(["stage46-legacy",INDEX_POLICY_20261202].includes(membershipPolicy),"unknown membership policy");
 const revised=membershipPolicy===INDEX_POLICY_20261202;
 assert.equal(typeof identityLookup,"function");assert.equal(typeof correspondenceLookup,"function");assert.ok(semanticGraph?.query);
 function evaluate(q){
  const base={schema:"interal-stage46-decision/1",scope:structuredClone(q),familyId:q.familyId??null,lexeme:q.lemma??null,lexemeId:q.lexemeId??null,senseId:q.senseId??null,lexicalHead:null,headAlternatives:[],nationalForm:q.nationalForm??null,frequency:{status:"not_evaluated",source:"stage4.7"},workingMembership:false,establishesMembership:false,productionChanged:false,reasons:[]};
  const finish=(status,reasons,extra={})=>({...base,...extra,status,reasons});
  if(!verifiedScope(q))return finish(STATUS.unknown,["exact_family_lexeme_sense_correspondence_required"]);
  const identity=identityLookup(q);
  if(!identity||!exact(identity,q)||identity.familyId!==q.familyId||identity.unregisteredScopeId!==q.unregisteredScopeId||identity.exists!==true||identity.senseVerified!==true||!nonempty(identity.gloss)||!Array.isArray(identity.sources)||!identity.sources.length)return finish(STATUS.unknown,["exact_lexical_reading_not_verified"]);
  const heads=(identity.heads??[]).filter(h=>h.status==="confirmed"&&nonempty(h.id??h.headId));base.headAlternatives=structuredClone(identity.heads??[]);base.lexicalHead=heads.length===1?heads[0].id??heads[0].headId??null:null;base.identity=identity;
  const g=correspondenceLookup(q),sem=semanticGraph.query(q);base.correspondence=g??null;base.semantic=sem;base.sources=[...identity.sources,...(sem.evidence??[])];
  const scoped=exact(g,q),proof=scoped?lookupProof(g):[],contradiction=scoped&&g.status==="unresolved"&&g.decisions?.some(d=>d.status==="confirmed")&&g.decisions.some(d=>rejectStates.has(d.status));
  base.morphologicalAnalysis=proof.map(d=>({id:d.id,checks:d.checks,span:d.span,transformations:d.transformations,analysis:d.historical?.analyses??null,note:d.morphologicalNote??null}));
  base.etymologicalPaths=proof.map(d=>({id:d.id,path:d.historical?.route??d.route??null,note:d.historicalNote??null}));
  const provenExclusion=scoped&&rejectStates.has(g.status)&&g.decisions?.some(d=>rejectStates.has(d.status)&&(d.evidence?.length||d.contrastHistory?.evidence?.length));
  base.gates={existence:true,sense:true,correspondence:proof.length>0&&g.status==="confirmed",historicalMorphology:proof.some(d=>d.historical?.route?.paths?.length||d.route?.paths?.length),admissibleForm:proof.length>0&&g.status==="confirmed",nonDeformed:proof.length>0&&g.status==="confirmed",semantic:sem.status==="documented_path",consistent:!contradiction&&sem.status!=="contradictory"};
  if(revised){
   // Semantics describes association with the target, not the identity of the
   // historical branch. Identity and correspondence evidence still gate eligibility.
   base.membershipPolicy=membershipPolicy;
   base.associationEvidenceStatus=sem.status;
   base.gates.consistent=!contradiction;
   delete base.gates.semantic;
  }
  if(contradiction||(!revised&&sem.status==="contradictory"))return finish(STATUS.conflict,["contradictory_scoped_evidence"]);
  if(provenExclusion)return finish(STATUS.negative,["documented_correspondence_exclusion",g.status]);
  if(!revised&&sem.status==="documented_contrast")return finish(STATUS.negative,["documented_semantic_contrast"]);
  const missing=Object.entries(base.gates).filter(([,v])=>!v).map(([k])=>k);if(missing.length)return finish(STATUS.unknown,missing.map(k=>"unverified_"+k));
  return applyFrequencyReceipt(finish(STATUS.noFrequency, ["frequency_stage4_7_not_evaluated"], {
   linguisticStatus:STATUS.admissible,establishesLinguisticMembership:true
  }),frequencyLookup?.(q));
 }
 return {evaluate,semanticFingerprint:semanticGraph.fingerprint,membershipPolicy};
}
// A frequency refresh projects new observations onto an archived linguistic decision.
export function applyFrequencyReceipt(decision, receipt) {
 if(decision.linguisticStatus!==STATUS.admissible)return decision;
 const base={...decision,workingMembership:false,establishesMembership:false};
 if(!receipt)return {...base,status:STATUS.noFrequency,reasons:["linguistic_gates_satisfied","frequency_stage4_7_not_evaluated",...(base.lexicalHead?[]:["lexical_head_unresolved"])]};
 assert.ok(receipt.scope===scopeKey(base.scope)&&["confirmed","unconfirmed","unknown","contradictory"].includes(receipt.status)&&receipt.verifier==="stage4.7","frequency receipt scope/verifier mismatch");
 base.frequency=structuredClone(receipt);
 if(receipt.status==="contradictory")return {...base,status:STATUS.conflict,reasons:["contradictory_frequency_receipt"]};
 if(receipt.status==="confirmed"){
  assert.ok(/^[a-f0-9]{64}$/.test(receipt.receiptSHA256??"")&&receipt.evidence?.some(e=>
   e.lexemeId===base.lexemeId&&e.language===base.scope.language&&
   (e.senseId===null||e.senseId===base.senseId)&&e.ipm?.[0]>0&&
   receipt.observations?.some(o=>o.sourceId===e.sourceId&&o.sourceSHA256===e.sourceSHA256&&o.status==="positive")),
  "confirmed frequency requires a scoped positive IPM observation");
 }
 if(receipt.status!=="confirmed"||!base.lexicalHead||!base.scope.familyId)return {...base,status:STATUS.noFrequency,
  reasons:[...(receipt.status!=="confirmed"?["frequency_unconfirmed"]:[]),...(base.lexicalHead?[]:["lexical_head_unresolved"]),...(base.scope.familyId?[]:["family_unregistered"])]};
 return {...base,status:STATUS.working,reasons:["all_linguistic_gates_and_frequency_verified"],workingMembership:true,establishesMembership:true};
}
// 4.5 spelling buckets carry discovery provenance, not lexical identities.
export function candidateReadings(bucket,{familyId,elementId,nationalForm}){
 assert.ok(LANGS.includes(bucket.language)&&nonempty(bucket.lemma)&&nonempty(familyId)&&nonempty(elementId)&&nonempty(nationalForm));
 const readings=new Map(),unresolved=[];
 for(const o of bucket.observations??[]){
  if(o.formOnly||!nonempty(o.lexemeId)||!Array.isArray(o.senseIds)||!o.senseIds.length){unresolved.push({observationId:o.id,reason:"no_verified_sense_identity"});continue}
  assert.equal(o.language,bucket.language);
  for(const sid of o.senseIds){assert.ok(nonempty(sid));const q={familyId,elementId,language:o.language,lemma:bucket.lemma,lexemeId:o.lexemeId,senseId:sid,nationalForm},k=scopeKey(q),r=readings.get(k)??{query:q,observations:[],discoveryPaths:bucket.paths??[]};r.observations.push(o);readings.set(k,r)}
 }
 return {readings:[...readings.values()],unresolved,status:"requires_exact_identity_and_documentary_review",establishesMembership:false};
}
