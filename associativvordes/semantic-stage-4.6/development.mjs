import assert from "node:assert/strict";
import {readFileSync,writeFileSync,renameSync,existsSync,unlinkSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {scopeIdentity} from "../historical-analysis-stage-4.3/identity-bridge.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {completeRegistry} from "../national-correspondence-stage-4.4/complete-registry.mjs";
import {formalCandidates} from "../national-correspondence-stage-4.4/search.mjs";
import {compileSemanticGraph,createMembershipEngine,scopeKey,STATUS,LANGS} from "./engine.mjs";
import {associationRequest,associationScore} from "./association.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const sha=b=>createHash("sha256").update(b).digest("hex");
const targets={ag:"act do action",anim:"soul",aud:"listen hear hearing",civ:"citizen",dent:"tooth teeth",ferr:"iron",flu:"flow",form:"form shape",liber:"free freedom",manu:"hand",mor:"die death",pan:"bread",ped:"foot feet",regul:"rule",sal:"salt",son:"sound",tag:"touch",voc:"call voice",scrib:"write writing",posit:"put place",solu:"solve resolve",inter:"between",ment:"result action",struct:"structure arrangement"};
const grammarMeanings={"root:interal:scriber:write":"писать","root:interal:poner:put":"класть, помещать","stage44:element:solu":"решать, разрешать","stage44:element:inter":"между","stage44:element:-ment":"результат действия","root:interal:struct:grammar":"структура, строение"};
const order=(a,b)=>a<b?-1:a>b?1:0;
const excluded=new Set(["deformed","accidental","different_branch","rejected"]);
const stop=new Set(["the","a","an","of","to","in","by","for","or","and","is","with","that","one","from","as","on","it","its","be","being"]);
function tokens(s){return new Set((s.toLowerCase().match(/\p{L}+/gu)??[]).filter(t=>!stop.has(t)))}
function ngrams(s){const out=new Set();for(const t of tokens(s)){const x=" "+t+" ";for(let i=0;i+3<=x.length;i++)out.add(x.slice(i,i+3))}return out}
function overlap(a,b){return [...a].filter(x=>b.has(x)).length}
function jaccard(a,b){return overlap(a,b)/(new Set([...a,...b]).size||1)}
// Prediction inputs intentionally omit membership/correspondence gold labels.
export function compileDevelopment({graphCompiler=compileSemanticGraph}={}){
 const dev=json("../experimental-stage-3.2/reviewed-cases.json"),old=json("../national-correspondence-stage-4.4/review-data.json"),fresh=json("../national-correspondence-stage-4.4/fresh-review.json");
 const ann=json("semantic-annotations.json"),meta=json("../national-correspondence-stage-4.4/documentary-annotations.json").familyMetadata;
 assert.equal(ann.schema,"interal-stage46-semantic-annotations/1");assert.ok(dev.rows.every(r=>r.role==="development_diagnostic"));
 const {unified,report}=completeRegistry(),groups=Object.values(report.registry).flat(),byId=new Map(),plan=new Map(),annotation=new Map(ann.rows.map(a=>[a.id,a]));
 assert.equal(annotation.size,ann.rows.length);
 for(const m of meta.rows){const r=unified.expanded.records.find(x=>x.familyId===m.familyId);assert.ok(r);const id=unified.elementAliases[r.normativeId]??r.normativeId;plan.set(id,{...m,elementId:id,kind:m.reportedKind})}
 for(const e of old.elements){const id=unified.elementAliases[e.id]??e.id;if(!plan.has(id)){assert.ok(grammarMeanings[id]);plan.set(id,{familyId:null,unregisteredScopeId:"stage46:unregistered:"+id,elementId:id,form:e.form,meaning:grammarMeanings[id],kind:e.kind})}}
 assert.equal(plan.size,24);
 const allRows=new Map([...dev.rows.map(r=>[r.id,{raw:r,kind:"development-3.2"}]),...old.rows.map(r=>[r.id,{raw:r,kind:"original-4.4"}]),...fresh.rows.map(r=>[r.id,{raw:r,kind:"additional-documentary"}])]);
 const sources=new Map([...Object.entries(dev.sources).map(([k,v])=>["development-3.2:"+k,{id:k,source:v.publisher,revision:v.edition,locator:v.article+"; "+v.locator,url:v.url,fact:v.fact,lineage:v.dependency_group,rawSHA256:v.source_bytes_sha256??null,receipt:v.receipt_status??null}]),...old.sources.map(v=>["original-4.4:"+v.id,{id:v.id,source:v.name,revision:v.version,locator:v.locator,url:v.url,fact:v.summary,lineage:v.name,rawSHA256:null}]),...fresh.sources.map(v=>["additional-documentary:"+v.id,{id:v.id,source:v.name,revision:v.version,locator:v.locator,url:v.url,fact:v.summary,lineage:v.name,rawSHA256:null}])]);
 function allowed(raw,kind){
  if(kind==="development-3.2"||kind==="additional-documentary")return raw.evidence;
  return [...new Set([...(raw.morphology??[]),...(raw.routeEvidence??[]),...(raw.history??[]).flatMap(h=>h.evidence??[]),...(raw.functional?.evidence??[]),...(raw.exclusion?.evidence??[]),...(raw.contrastHistory?.evidence??[]),...(raw.candidateEvidence??[]),...(raw.operations??[]).filter(o=>o[3]).map(o=>o[3])])];
 }
 const doc={schema:"interal-stage46-semantic-graph/1",nodes:[],sources:[],edges:[],contrasts:[]},identities=new Map(),queries=[],sourceIds=new Set(),mappedAnnotations=new Set();
 const snapshot=unified.identities.snapshot(),nativeSenses=new Map(snapshot.senses.map(s=>[s.id,s]));
 for(const g of groups){
  const m=plan.get(g.elementId);assert.ok(m,g.elementId);
  const q={familyId:m.familyId,...(m.unregisteredScopeId?{unregisteredScopeId:m.unregisteredScopeId}:{}),elementId:g.elementId,language:g.language,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm,lemma:g.lemma};
  const key=scopeKey(q),suffix=digest(key),target="target:"+suffix,sense="sense:"+suffix;
  assert.ok(!identities.has(key));
  const ident=scopeIdentity(unified.identities,{language:q.language,form:q.lemma},q);
  const senseRecord=nativeSenses.get(q.senseId);assert.equal(senseRecord.lexemeId,q.lexemeId);
  const sourceRows=g.decisions.map(d=>{const x=allRows.get(d.id);assert.ok(x,d.id);assert.equal(x.kind,d.source);assert.equal(x.raw.language,q.language);assert.equal(x.raw.lemma,q.lemma);return {id:d.id,...x}});
  const preferred=sourceRows.find(x=>x.kind==="development-3.2")??sourceRows[0],gloss=preferred.raw.sense??preferred.raw.gloss;
  // Editorial generic/unspecified reading has no verified sense even if a
  // placeholder ID exists. Documentary rows establish a reading only inside
  // the archived review, not cross-source canonical identity.
  const verified=typeof gloss==="string"&&gloss.trim()&&!/unspecified homographic reading/i.test(gloss);
  doc.nodes.push({id:target,scope:key,kind:"target",language:"interal",gloss:m.meaning},{id:sense,scope:key,kind:"national_sense",language:q.language,lexemeId:q.lexemeId,senseId:q.senseId,gloss});
  function addSource(kind,k,rowId){
   const s=sources.get(kind+":"+k);assert.ok(s?.fact&&s.locator&&s.revision,"missing source "+kind+":"+k);
   const id="evidence:"+digest([key,kind,k,rowId]),e={...s,id,originalSourceId:k,reviewRowId:rowId,scope:key,authority:"reviewed_documentary_summary",factSHA256:digest(s.fact),sourceArchiveKind:kind};
   if(!sourceIds.has(id)){doc.sources.push(e);sourceIds.add(id)}return e;
  }
  const lexicalSources=[];
  for(const x of sourceRows){
   const ids=allowed(x.raw,x.kind);
   for(const k of ids)if(sources.has(x.kind+":"+k))lexicalSources.push(addSource(x.kind,k,x.id));
   const a=annotation.get(x.id);if(!a)continue;
   assert.equal(a.meaning,x.raw.sense??x.raw.gloss);
   assert.ok(a.evidence.every(k=>ids.includes(k)),"semantic source outside reviewed reading "+x.id);
   const refs=a.evidence.map(k=>addSource(x.kind,k,x.id).id);
   doc.edges.push({id:"semantic:"+x.id,scope:key,from:target,to:sense,type:a.type,status:"proven",direction:"base_to_result",explanation:a.rationale,granularity:"documented_endpoint_relation_not_invented_intermediate_senses",evidence:refs,review:{method:"documentary_reading_review",reviewer:"stage4.6 single-agent review of archived summary",rationale:a.rationale}});
   mappedAnnotations.add(x.id);
  }
  const identity={...q,exists:!!verified&&lexicalSources.length>0,senseVerified:!!verified&&lexicalSources.length>0,gloss,senseRecord,heads:ident.heads,sources:lexicalSources,identityScope:"archived_documentary_reading_only"};
  identities.set(key,identity);queries.push({q,plan:m,sourceRows:sourceRows.map(x=>({id:x.id,kind:x.kind})),gloss,originalSenseKey:preferred.raw.sense_key??null});
  for(const x of sourceRows){assert.ok(!byId.has(x.id));byId.set(x.id,{q,plan:m,gloss:x.raw.sense??x.raw.gloss,sourceKind:x.kind})}
 }
 assert.equal(mappedAnnotations.size,annotation.size);assert.equal(byId.size,130);assert.equal(queries.length,127);
 const graph=graphCompiler(doc),engine=createMembershipEngine({identityLookup:q=>identities.get(scopeKey(q)),correspondenceLookup:q=>unified.lookup(q),semanticGraph:graph});
 return {queries,byId,doc,graph,engine,plan,registryFingerprint:report.sourceRegistryFingerprint,dev,originalControls:json("../national-correspondence-stage-4.4/controls.json"),freshControls:json("../national-correspondence-stage-4.4/fresh-controls.json")};
}
const ratio=(n,d)=>d?n/d:null;
export function metrics(rows,method){
 const known=rows.filter(r=>["confirmed","rejected"].includes(r.reference));
 const positive=known.filter(r=>r.reference==="confirmed"),negative=known.filter(r=>r.reference==="rejected");
 const tp=positive.filter(r=>r.predictions[method]==="positive").length,fp=negative.filter(r=>r.predictions[method]==="positive").length,fn=positive.length-tp,tn=negative.length-fp;
 const explicitNeg=negative.filter(r=>r.predictions[method]==="negative").length,wrongNeg=positive.filter(r=>r.predictions[method]==="negative").length,up=positive.filter(r=>r.predictions[method]==="unknown").length,un=negative.filter(r=>r.predictions[method]==="unknown").length;
 return {labeled:known.length,positive:positive.length,negative:negative.length,unresolvedReference:rows.length-known.length,tp,fp,fn,tnBinary:tn,explicitNegative:explicitNeg,wrongExplicitNegative:wrongNeg,unknownPositive:up,unknownNegative:un,precision:ratio(tp,tp+fp),recall:ratio(tp,tp+fn),f1:ratio(2*tp,2*tp+fp+fn),decisionCoverage:ratio(known.length-up-un,known.length)};
}
export function run(options){
 const c=compileDevelopment(options),decisions=new Map(),cases=[];
 for(const item of c.queries){
  const d=c.engine.evaluate(item.q);assert.equal(d.workingMembership,false);
  const request=associationRequest(item.q,{form:item.plan.form,targetMeaning:item.plan.meaning,gloss:item.gloss,swow:{status:"unavailable",forward:null,reverse:null}});
  const association=associationScore(request);decisions.set(scopeKey(item.q),{...d,association,sourceRows:item.sourceRows});
 }
 for(const r of c.dev.rows){
  const item=c.byId.get(r.id),d=decisions.get(scopeKey(item.q));assert.ok(d);
  const formal=formalCandidates(item.plan.form,r.lemma,r.language),target=targets[item.plan.form],words=tokens(r.sense),goal=tokens(target);
  const lexical=overlap(words,goal)>0,similarity=jaccard(ngrams(r.sense),ngrams(target)),correspondence=d.correspondence?.status==="confirmed";
  const path=d.semantic?.status==="documented_path",proof=d.linguisticStatus===STATUS.admissible;
  // The formal and similarity baselines are diagnostic, not operational
  // acceptance rules. Missing positive proof is not an explicit rejection.
  const pred=b=>b?"positive":"unknown";
  const historical=!!d.correspondence?.decisions?.some(x=>x.historical?.route?.paths?.length||x.route?.paths?.length);
  const predictions={exact_form:pred(formal.some(h=>h.distance===0)),formal:pred(formal.length>0),definition_overlap:pred(lexical),char_ngram:pred(similarity>=0.15),historical:pred(historical),derivational_semantics:pred(path&&d.semantic.proofEdges.some(e=>e.type==="derivational_meaning")),semantic_graph:pred(path),correspondence_only:pred(correspondence),hybrid:proof?"positive":d.status===STATUS.negative?"negative":"unknown"};
  const exactReading=d.identity?.senseVerified===true&&d.identity.senseId===item.q.senseId&&d.identity.gloss===r.sense;
  cases.push({id:r.id,familyId:r.family_id,language:r.language,lemma:r.lemma,sense:r.sense,reference:r.membership_status,difficulty:r.difficulty,classes:r.classes,query:item.q,semanticTypes:d.semantic?.proofEdges.map(e=>e.type)??[],predictionStatus:d.status,exactReading,similarity,predictions});
 }
 const methods=Object.keys(cases[0].predictions),score=rs=>Object.fromEntries(methods.map(m=>[m,metrics(rs,m)]));
 const controls=[...c.originalControls.cases,...(Array.isArray(c.freshControls)?c.freshControls:c.freshControls.cases)].map(r=>{const i=c.byId.get(r.id),d=decisions.get(scopeKey(i.q));return {id:r.id,expectedCorrespondence:r.expected??null,decision:d.status,correspondence:d.correspondence?.status??null,scope:i.q}});
 const output={schema:"interal-stage46-development/1",scope:"93 open development readings and 37 prior correspondence controls; exact editorial replay, not independent gold; no new membership written",registryFingerprint:c.registryFingerprint,graphFingerprint:c.graph.fingerprint,sourceRows:c.byId.size,exactScopes:c.queries.length,annotations:c.doc.edges.length,metrics:score(cases),byLanguage:Object.fromEntries(LANGS.map(l=>[l,score(cases.filter(r=>r.language===l))])),byClass:Object.fromEntries([...new Set(cases.flatMap(r=>r.classes))].sort((a,b)=>a-b).map(k=>[k,score(cases.filter(r=>r.classes.includes(k)))])),hard:score(cases.filter(r=>r.difficulty==="hard")),senseExactReplay:{matched:cases.filter(r=>r.exactReading).length,total:cases.length,scope:"preservation of the reviewed reading, not automatic native sense disambiguation"},semanticPathTypes:c.doc.edges.reduce((a,e)=>(a[e.type]=(a[e.type]??0)+1,a),{}),statuses:[...decisions.values()].reduce((a,d)=>(a[d.status]=(a[d.status]??0)+1,a),{}),headResolved:[...decisions.values()].filter(d=>d.lexicalHead).length,workingMemberships:0,associationAvailable:0,unregisteredElementScopes:c.queries.filter(x=>x.q.familyId===null).length,productionChanged:false,independentTestUsed:false,cases,controls,decisions:[...decisions.values()],semanticGraph:c.doc};
 return output;
}
export function writeAtomic(path,result){
 assert.ok(!existsSync(path));const bytes=JSON.stringify(result,null,2)+"\n",tmp=path+"."+process.pid+".partial";
 try{writeFileSync(tmp,bytes,{flag:"wx"});renameSync(tmp,path)}finally{if(existsSync(tmp))unlinkSync(tmp)}
 return sha(bytes);
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
 const r=run();const sha256=process.argv[2]?writeAtomic(process.argv[2],r):digest(r);const {cases,controls,decisions,semanticGraph,byLanguage,byClass,...summary}=r;
 console.log("stage46 development "+JSON.stringify({...summary,reportSHA256:sha256}));
 console.log("stage46 language "+JSON.stringify(Object.fromEntries(Object.entries(byLanguage).map(([l,s])=>[l,s.hybrid]))));
 console.log("stage46 misses "+JSON.stringify(cases.filter(c=>c.reference==="confirmed"&&c.predictions.hybrid!=="positive").map(c=>[c.id,c.lemma,c.predictionStatus])));
}
