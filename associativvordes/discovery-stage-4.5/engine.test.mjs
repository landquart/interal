import test from "node:test";
import assert from "node:assert/strict";
import {discoverFamily,makeMemorySource,graphProvider,matches,LANGS} from "./engine.mjs";
import {formalCandidates} from "../national-correspondence-stage-4.4/search.mjs";
const r=(id,language,lemma,kind="dictionary")=>({id,source:"fixture",revision:"1",locator:id,language,lemma,kind,establishesMembership:false,establishesCorrespondence:false});
const base={elementId:"fixture:root",familyId:"fixture:family",form:"scrib",meaning:"write"};
test("prefilter preserves every accepted formal hit, including accents and short roots",()=>{
 for(const lang of LANGS)for(const root of ["ag","scrib","regul","écr","script","abcdefghi","сон"])for(const word of ["act","transcription","scribble","régulier","récrire","скрипт","сонорный","abcxefghi","ábcdefghi","écr","e\u0301crire","xxscribxx"]){
  const expected=formalCandidates(root,word,lang);
  assert.deepEqual(matches(root,word,lang,"exact"),expected.filter(h=>h.distance===0));
  assert.deepEqual(matches(root,word,lang,"approximate"),expected.filter(h=>h.distance>0));
 }
});
test("all six languages searched and same-spelling source records are retained",()=>{
 const source=makeMemorySource([...LANGS.map(l=>r(l,l,"scrib")),r("en2","en","scrib"),r("rare","fr","script")]);
 const result=discoverFamily({plan:{...base,keys:[{language:"fr",form:"script",origin:{channel:"confirmed_allomorph",review:"fixture"}}]},source});
 assert.ok(result.exhaustive);assert.equal(result.candidates.length,7);
 assert.equal(result.candidates.find(c=>c.language==="en").observations.length,2);
 assert.ok(result.candidates.every(c=>!c.establishesMembership));assert.equal(result.frontier.length,0);
});
test("unbounded graph traversal, cycles and branch/cognate barriers",()=>{
 const nodes=Array.from({length:22},(_,i)=>({id:String(i),language:"en",form:"opaque"+i,kind:"lexeme",branch:i===21?"other":"same"}));
 const e=(id,from,to,type="derivation",status="proven")=>({id,from,to,type,status,direction:"base_to_result",evidence:["proof"],review:{rationale:"fixture"}});
 const edges=Array.from({length:19},(_,i)=>e("edge"+i,String(i),String(i+1)));
 edges.push(e("cycle","19","0"),e("second","0","5"),e("cog","19","20","cognacy"),e("branch","19","21"));
 const graph=graphProvider({nodes,edges,evidence:[{id:"proof",authority:"documentary"}]});
 const result=discoverFamily({plan:{...base,graphSeeds:[{nodeId:"0",origin:{channel:"etymological",anchor:"fixture"}}]},source:makeMemorySource([]),graph});
 assert.equal(result.candidates.length,20);assert.ok(result.exhaustive);
 const task=result.tasks.find(t=>t.nodeId==="0");assert.equal(task.origins.length,2);
 assert.ok(!result.candidates.some(c=>["opaque20","opaque21"].includes(c.lemma)));
 const partial=discoverFamily({plan:{...base,graphSeeds:[{nodeId:"0",origin:{channel:"etymological",anchor:"fixture"}}]},source:makeMemorySource([]),graph,maxTasks:3});
 assert.equal(partial.exhaustive,false);
 const resumed=discoverFamily({plan:{...base,graphSeeds:[{nodeId:"0",origin:{channel:"etymological",anchor:"fixture"}}]},source:makeMemorySource([]),graph,checkpoint:partial.checkpoint});
 assert.deepEqual(resumed.candidates,result.candidates);assert.deepEqual(resumed.paths,result.paths);
 assert.throws(()=>discoverFamily({plan:base,source:makeMemorySource([]),checkpoint:partial.checkpoint}));
});
test("morphological proposals stop at source claims; reviewed form expansion requires exact identity",()=>{
 const a=r("a","en","scrib"),b=r("b","en","opaque"),c=r("c","en","opaque2");
 const source=makeMemorySource([a,b,c],[{id:"ab",from:"a",to:"b",locator:1},{id:"bc",from:"b",to:"c",locator:2}]);
 const query={elementId:base.elementId,language:"en",lemma:"scrib",lexemeId:"lex",senseId:"sense",nationalForm:"scrib"};
 const evaluator=()=>({...query,status:"confirmed",decisions:[{id:"fixture",status:"confirmed",surface:"scrib",checks:{localizable:true}}]});
 const result=discoverFamily({plan:base,source,reviewedSeeds:[{query,form:"scrib"}],reviewEvaluator:evaluator});
 assert.ok(result.candidates.some(x=>x.lemma==="opaque"));assert.ok(!result.candidates.some(x=>x.lemma==="opaque2"));
 assert.throws(()=>discoverFamily({plan:base,source,reviewedSeeds:[{query,form:"invented"}],reviewEvaluator:evaluator}));
});
test("model proposals need attestation; missing evidence is kept, never turned into acceptance",()=>{
 const source=makeMemorySource([r("a","en","opaque"),r("b","en","opaque","frequency")]);
 const modelCache=[{elementId:base.elementId,language:"en",model:"fixture",configuration:{},prompt:"fixture",rawResponse:"opaque, invented",proposals:["opaque","invented"]}];
 const result=discoverFamily({plan:base,source,modelCache});
 assert.equal(result.candidates.find(x=>x.lemma==="opaque").modelVerification.status,"attested_in_dictionary_and_corpus_inventory");
 assert.equal(result.unresolvedProposals.length,1);assert.equal(result.candidates.find(x=>x.lemma==="invented").observations.length,0);
});

test("optimized matcher is equivalent to stage 4.4 on exhaustive small variants",()=>{
 const alphabet=["a","b","é","я","-"];
 function words(n){if(n===0)return [""];return words(n-1).flatMap(w=>alphabet.map(a=>w+a))}
 for(const root of ["abab","abéa","яaba","абвгд","abcdef","abcdefghi"]){
  for(const w of [...words(4),...words(5), "abcde","abcxefghi","éabéa","a\u0301baba","aΣbΣ","abcdefghi"]){
   const expected=formalCandidates(root,w,"en");
   for(const mode of ["exact","approximate"])assert.deepEqual(matches(root,w,"en",mode),expected.filter(h=>mode==="exact"?h.distance===0:h.distance>0));
  }
 }
});
