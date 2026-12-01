import test from "node:test";
import assert from "node:assert/strict";
import {compileSemanticGraph,createMembershipEngine,scopeKey,STATUS,TYPES,candidateReadings} from "./engine.mjs";
import {associationRequest,associationScore} from "./association.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
const q={familyId:"fixture:family",elementId:"fixture:element",language:"en",lexemeId:"lex:1",senseId:"sense:1",nationalForm:"scrib",lemma:"scribe"};
const scope=scopeKey(q),source={id:"source",scope,source:"fixture",revision:"1",locator:"fixture",fact:"fixture fact",factSHA256:digest("fixture fact"),authority:"reviewed_documentary_summary"},review={method:"documentary_reading_review",reviewer:"fixture",rationale:"fixture"};
const target={id:"t",scope,kind:"target",language:"interal",gloss:"write"},national={id:"n",scope,kind:"national_sense",language:"en",gloss:"writing",lexemeId:q.lexemeId,senseId:q.senseId};
const edge=(id,from,to,type="derivational_meaning",status="proven")=>({id,scope,from,to,type,status,direction:"base_to_result",explanation:"fixture",evidence:["source"],review});
const doc=(edges=[edge("e","t","n")],contrasts=[])=>({nodes:[target,national],sources:[source],edges,contrasts});
const identity={...q,exists:true,senseVerified:true,gloss:"writing",sources:[source],heads:[]};
const proof={id:"correspondence",status:"confirmed",kind:"root",checks:{locality:true,structuralPreservation:true,morphology:true,localizable:true},route:{paths:[{steps:["h"]}]},evidence:[source]};
const corr={...q,status:"confirmed",decisions:[proof]};
const create=(graph=compileSemanticGraph(doc()),c=corr,i=identity,frequencyLookup)=>createMembershipEngine({identityLookup:()=>i,correspondenceLookup:()=>c,semanticGraph:graph,frequencyLookup});
test("all eight semantic relations are supported by reviewed exact-scope edges",()=>{for(const t of TYPES)assert.equal(compileSemanticGraph(doc([edge("e","t","n",t)])).query(q).status,"documented_path")});
test("unbounded paths, alternatives and cycles preserved",()=>{
 const d=doc([]);for(let i=0;i<32;i++)d.nodes.push({id:"h"+i,scope,kind:"historical_sense",language:"la",gloss:"fixture"+i});
 d.edges=[edge("start","t","h0"),...Array.from({length:31},(_,i)=>edge("p"+i,"h"+i,"h"+(i+1))),edge("end","h31","n"),edge("cycle","h31","h10"),edge("alternate","h30","n")];
 const r=compileSemanticGraph(d).query(q);assert.equal(r.status,"documented_path");assert.equal(r.proofEdges.length,d.edges.length);assert.ok(r.paths[0].steps.length>30);
});
test("model proposals, absent semantic facts, cross-scope references cannot prove membership",()=>{
 const d=doc([edge("e","t","n","metaphor","proposed")]);d.sources[0]={...source,authority:"model_proposal"};
 assert.equal(create(compileSemanticGraph(d)).evaluate(q).status,STATUS.unknown);
 d.edges[0].status="proven";assert.throws(()=>compileSemanticGraph(d));
 const wrong=doc();wrong.sources[0]={...source,scope:"foreign"};assert.throws(()=>compileSemanticGraph(wrong));
 const changed=doc();changed.sources[0]={...source,fact:"tampered"};assert.throws(()=>compileSemanticGraph(changed));
});
test("gates cannot compensate one another; admissibility independent of A and IPM",()=>{
 const r=create().evaluate(q);assert.equal(r.status,STATUS.noFrequency);assert.equal(r.linguisticStatus,STATUS.admissible);assert.equal(r.workingMembership,false);assert.equal(r.lexicalHead,null);
 for(const k of ["locality","structuralPreservation","morphology","localizable"]){
  const d={...corr,decisions:[{...proof,checks:{...proof.checks,[k]:false}}]};assert.equal(create(undefined,d).evaluate(q).status,STATUS.unknown);
 }
 const noRoute={...corr,decisions:[{...proof,route:null}]};assert.equal(create(undefined,noRoute).evaluate(q).status,STATUS.unknown);
 const affix={...corr,decisions:[{...proof,kind:"affix",checks:{...proof.checks,functional:false}}]};assert.equal(create(undefined,affix).evaluate(q).status,STATUS.unknown);
});
test("negative vs unknown, identity and family isolation, contradictory evidence",()=>{
 const negative={...corr,status:"deformed",decisions:[{...proof,status:"deformed"}]};assert.equal(create(undefined,negative).evaluate(q).status,STATUS.negative);
 assert.equal(create(undefined,{...corr,status:"unsupported",decisions:[]}).evaluate(q).status,STATUS.unknown);
 assert.equal(create().evaluate({...q,senseId:"other"}).status,STATUS.unknown);
 assert.equal(create().evaluate({...q,familyId:"other"}).status,STATUS.unknown);
 const contrast={id:"contra",scope,target:"t",sense:"n",status:"proven",explanation:"fixture",review,evidence:["source"]};
 assert.equal(create(compileSemanticGraph(doc([], [contrast]))).evaluate(q).status,STATUS.negative);
 assert.equal(create(compileSemanticGraph(doc([edge("e","t","n")],[contrast]))).evaluate(q).status,STATUS.conflict);
 const conflict={...corr,status:"unresolved",decisions:[proof,{...proof,status:"accidental"}]};assert.equal(create(undefined,conflict).evaluate(q).status,STATUS.conflict);
});
test("stage 4.7 receipt and actual head required for working membership",()=>{
 const e={lexemeId:q.lexemeId,senseId:q.senseId,language:q.language,sourceId:"en/fixture.json",sourceSHA256:"a".repeat(64),ipm:[0.000001,0.000001]};
 const f={scope,status:"confirmed",verifier:"stage4.7",receiptSHA256:"0".repeat(64),evidence:[e],observations:[{...e,status:"positive"}]};
 assert.equal(create(undefined,corr,identity,()=>f).evaluate(q).status,STATUS.noFrequency);
 const withHead={...identity,heads:[{headId:"head:1",status:"confirmed"}]};
 assert.equal(create(undefined,corr,withHead,()=>f).evaluate(q).status,STATUS.working);
 assert.throws(()=>create(undefined,corr,withHead,()=>({...f,scope:"foreign"})).evaluate(q));
 assert.throws(()=>create(undefined,corr,withHead,()=>({...f,evidence:[{...e,ipm:[0,1]}]})).evaluate(q));
});
test("4.5 spelling buckets do not merge source senses or turn form-only records into lexemes",()=>{
 const b={language:"en",lemma:"scribe",paths:["fixture"],observations:[{id:"a",language:"en",lexemeId:"a",senseIds:["s1","s2"]},{id:"b",language:"en",lexemeId:"b",senseIds:["s3"]},{id:"inf",language:"en",formOnly:true}]};
 const r=candidateReadings(b,q);assert.equal(r.readings.length,3);assert.equal(r.unresolved.length,1);assert.equal(r.establishesMembership,false);
});
test("current A=Di and P=F*A/100; missing second model preserves full interval",()=>{
 const req=associationRequest(q,{form:"scrib",targetMeaning:"write",gloss:"writing",swow:{status:"unavailable"}}),response=(role,model,Di,Pr,Sh)=>({role,model,revision:"fixture",parameters:{},prompt:"same prompt",requestSHA256:digest(req),primaryResponseProvided:false,rawResponse:JSON.stringify({Di,Pr,Sh,rationale:"fixture"})});
 const primary=response("primary","Qwen-fixture",75,100,25),reviewer=response("reviewer","DeepSeek-fixture",50,0,100),frequency={nominal:60,interval:[60,60]};
 const r=associationScore(req,{primary,reviewer,frequency});assert.equal(r.nominalA,75);assert.equal(r.nominalP,45);assert.deepEqual(r.A,[50,75]);assert.deepEqual(r.P,[30,45]);assert.equal(r.swowBonus,0);
 const m=associationScore(req,{primary,frequency});assert.deepEqual(m.A,[0,100]);assert.equal(m.nominalA,75);assert.equal(m.reviewComplete,false);assert.equal(m.automaticCalculationAcceptance,false);
 assert.equal(associationScore(req,{primary:response("primary","Qwen-fixture",101,0,0)}).nominalA,null);
 assert.equal(associationScore(req,{primary,reviewer:{...reviewer,primaryResponseProvided:true},frequency}).reviewComplete,false);
 assert.equal(associationScore(req,{primary:{...primary,requestSHA256:"wrong"},reviewer,frequency}).nominalA,null);
});

test("owner 2026-12-02 index policy: target semantic relation is not an eligibility gate",()=>{
 const revised=(sem,c=corr,i=identity)=>createMembershipEngine({identityLookup:()=>i,correspondenceLookup:()=>c,semanticGraph:{query:()=>({status:sem,evidence:[]})},membershipPolicy:"owner-2026-12-02-index"}).evaluate(q);
 for(const s of ["unresolved","documented_contrast","contradictory","documented_path"]){
  const r=revised(s);assert.equal(r.linguisticStatus,STATUS.admissible);assert.equal(r.status,STATUS.noFrequency);assert.equal(r.associationEvidenceStatus,s);assert.equal(r.workingMembership,false);
 }
 for(const s of ["deformed","accidental","different_branch"]){
  const bad={...corr,status:s,decisions:[{...proof,status:s}]};assert.equal(revised("documented_path",bad).status,STATUS.negative);
 }
 assert.equal(revised("documented_path",{...corr,decisions:[{...proof,route:null}]}).status,STATUS.unknown);
 assert.equal(revised("documented_path",corr,{...identity,senseVerified:false}).status,STATUS.unknown);
 assert.equal(revised("documented_path",{...corr,status:"unresolved",decisions:[proof,{...proof,status:"deformed"}]}).status,STATUS.conflict);
 for(const k of ["locality","structuralPreservation","morphology","localizable"]){
  assert.equal(revised("documented_path",{...corr,decisions:[{...proof,checks:{...proof.checks,[k]:false}}]}).status,STATUS.unknown);
 }
});
