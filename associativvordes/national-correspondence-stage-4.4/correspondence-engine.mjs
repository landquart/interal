import assert from "node:assert/strict";
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";
import {stable,normalize} from "../lexical-identity-stage-4.2/identity.mjs";
import {createProjectionSearch} from "./projection-search.mjs";
import {formalCandidates} from "./search.mjs";
import {completeRegistry} from "./complete-registry.mjs";
import {archivedBridge} from "./archived-identity-bridge.mjs";
import {createGlemmLocatorIndex} from "./glemm-locator-index.mjs";
import {createWiktextractSourceIndex,createRecoveredReadingBridge} from "./wiktextract-recovery.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const text=x=>typeof x==="string"&&x.trim().length>0;
const langs=new Set(["en","de","fr","es","it","ru"]);
const unsupported=reason=>({status:"unsupported",reason,establishesMembership:false});
const candidate=x=>({...x,establishesCorrespondence:false,establishesMembership:false});
const unique=xs=>[...new Map(xs.map(x=>[stable(x),x])).values()];
const wordKey=(elementId,language,lemma)=>stable([elementId,language,lemma.normalize("NFC")]);

// Native source traversal supplies hypotheses only, even when the source ID is exact.
export function createNativeWordIndex(report,revision){
 assert.equal(report.schema,"interal-stage44-native-discovery/1");
 assert.equal(report.source.revision,revision);
 assert.equal(report.summary.automaticallyConfirmed,0);
 assert.equal(report.productionChanged,false);
 assert.equal(report.independentTestUsed,false);
 const graphs=new Map(report.graphs.map(g=>[g.anchorId,g]));
 const index=new Map(),coverage=new Map();
 for(const family of report.families){
  assert.ok(!coverage.has(family.familyId));
  let exhaustive=family.anchorIds.length>0;
  for(const anchorId of family.anchorIds){
   const graph=graphs.get(anchorId);assert.ok(graph&&graph.anchorId===anchorId);
   exhaustive&&=graph.exhaustive===true;
   for(const c of graph.candidates){
    assert.ok(langs.has(c.language)&&text(c.form)&&text(c.id)&&c.locator);
    assert.equal(c.establishesCorrespondence,false);assert.equal(c.establishesMembership,false);
    const key=stable([family.familyId,c.language,normalize(c.language,c.form).exact]);
    const list=index.get(key)??[];
    list.push(candidate({channel:"native_historical",nativeId:c.id,anchorId,lemma:c.form,
      locator:c.locator,sourceRevision:revision,sourceFingerprint:report.source.fingerprint}));
    index.set(key,list);
   }
  }
  coverage.set(family.familyId,{status:family.anchorIds.length?"available":"no_anchor",exhaustive});
 }
 return ({familyId,language,lemma})=>({
  ...(coverage.get(familyId)??{status:"not_indexed",exhaustive:false}),
  candidates:structuredClone(index.get(stable([familyId,language,normalize(language,lemma).exact]))??[])
 });
}

export function createCorrespondenceEngine({unified,originalElements,metadata,projectionData,baseGraph,archived,nativeIndex,glemmIndex,wiktextractIndex,recoveredBridge}){
 const canonical=id=>unified.elementAliases[id]??id;
 const catalog=new Map(),familyMap=new Map(),byWord=new Map(),reviewedKeys=new Map();
 const originalIds=new Map(),expandedIds=new Map();
 function addElement(e,owner){
  const id=canonical(e.id),previous=catalog.get(id);
  assert.ok(text(e.id)&&text(e.form)&&["root","affix","preposition"].includes(e.kind));
  if(previous)assert.equal(stable([previous.form,previous.kind]),stable([e.form,e.kind]),"Conflicting normative element metadata");
  else catalog.set(id,{...e,id});
  const ownerIds=owner==="original"?originalIds:expandedIds;
  ownerIds.set(id,e.id);
 }
 for(const e of originalElements)addElement(e,"original");
 for(const e of unified.expanded.document.elements)addElement(e,"expanded");
 for(const r of unified.expanded.records){
  const id=canonical(r.normativeId),f=metadata.rows.find(x=>x.familyId===r.familyId);
  assert.ok(f&&catalog.get(id)?.form===f.form);
  if(familyMap.has(id))assert.equal(familyMap.get(id),f.familyId);
  familyMap.set(id,f.familyId);
 }
 for(const g of Object.values(unified.snapshot()).flat()){
  assert.ok(catalog.has(canonical(g.elementId)),"Unregistered normative element");
  const key=wordKey(canonical(g.elementId),g.language,g.lemma),list=byWord.get(key)??[];
  list.push(g.nationalForm);byWord.set(key,list);
  // Previously confirmed localized forms can be exact *search keys* for this
  // element and language. The supporting reading remains separate. These keys
  // confer no permission on the word being searched, even if it is identical.
  if(g.status==="confirmed"&&catalog.get(canonical(g.elementId)).kind==="root"){
   const k=stable([canonical(g.elementId),g.language]),forms=reviewedKeys.get(k)??new Map();
   for(const d of g.decisions){
    if(d.status!=="confirmed"||!d.span||!d.checks?.localizable||!d.evidence?.length)continue;
    const form=d.surface??g.nationalForm;
    if(!/^\p{L}[\p{L}\p{M}]*$/u.test(form))continue;
    const refs=forms.get(form)??[];
    refs.push({decisionId:d.id,lexemeId:g.lexemeId,senseId:g.senseId,lemma:g.lemma,span:d.span,evidence:d.evidence.map(e=>e.id)});
    forms.set(form,refs);
   }
   reviewedKeys.set(k,forms);
  }
 }
 for(const d of archived?.summary.diagnostics??[]){
  if(d.scopeStatus!=="reviewed_exact_reading")continue;
  const key=wordKey(canonical(d.source.elementId),d.source.language,d.lemma),list=byWord.get(key)??[];
  list.push(d.source.nationalForm);byWord.set(key,list);
 }
 const projected=createProjectionSearch(projectionData,baseGraph,metadata);
 function validateRequest(q){
  if(!q||!catalog.has(canonical(q.elementId))||!langs.has(q.language)||!text(q.lemma))
   throw Error("Known normative element, language and lemma required");
  if((q.lexemeId!==undefined||q.senseId!==undefined)&&(!text(q.lexemeId)||!text(q.senseId)))
   throw Error("Both exact lexical IDs are required");
  if(q.span!==undefined&&q.span!==null&&(!Array.isArray(q.span)||q.span.length!==2||
     !q.span.every(Number.isSafeInteger)||q.span[0]<0||q.span[1]<=q.span[0]||
     q.span[1]>Array.from(q.lemma.normalize("NFC")).length))throw Error("Invalid requested boundary");
 }
 function evaluate(q){
  validateRequest(q);
  if(!text(q.lexemeId)||!text(q.senseId)||!text(q.nationalForm))return unsupported("exact_reading_and_form_required");
  const result=unified.lookup(q);
  if(result.status!=="unsupported")return result;
  // Archive lookup is restricted to the exact previously checked source scope.
  const prior=archived?.lookup({...q,elementId:canonical(q.elementId)});
  if(prior&&prior.status!=="unsupported")return prior;
  const recovered=recoveredBridge?.lookup({...q,elementId:canonical(q.elementId)});
  return recovered&&recovered.status!=="unsupported"?recovered:result;
 }
 function discover(q){
  validateRequest(q);
  const id=canonical(q.elementId),element=catalog.get(id),familyId=familyMap.get(id);
  const form=element.kind==="affix"?element.form.replace(/^-|-$/g,""):element.form;
  const candidates=(familyId?projected({familyId,language:q.language,word:q.lemma}):
    formalCandidates(form,q.lemma,q.language)).map(candidate);
  for(const [key,origins] of reviewedKeys.get(stable([id,q.language]))??[]){
   if(key.toLocaleLowerCase(q.language)===form.toLocaleLowerCase(q.language))continue;
   for(const hit of formalCandidates(key,q.lemma,q.language).filter(h=>h.distance===0)){
    candidates.push(candidate({...hit,channel:"reviewed_form_key",projection:{key,elementId:id,language:q.language,
      origins:structuredClone(origins),scope:"search_hypothesis_only"}}));
   }
  }
  const historic=[];
  for(const [owner,ids,registry] of [["original",originalIds,unified.originalRegistry],["expanded",expandedIds,unified.expanded.registry]]){
   const local=ids.get(id);if(!local)continue;
   const packet=registry.discoverHistorical({elementId:local,language:q.language,lemma:q.lemma,
    ...(q.lexemeId?{lexemeId:q.lexemeId,senseId:q.senseId}:{}),
    ...(q.maxStates!==undefined?{maxStates:q.maxStates}:{})});
   historic.push({owner,...packet});
  }
  const native=nativeIndex&&familyId?nativeIndex({familyId,language:q.language,lemma:q.lemma}):
   {status:nativeIndex?"not_indexed":"not_supplied",exhaustive:false,candidates:[]};
  const glemm=glemmIndex?glemmIndex.lookup({language:q.language,lemma:q.lemma}):{status:"not_supplied",exhaustiveForProjection:false,exhaustiveForCorrespondence:false,candidates:[]};
  const wiktextract=wiktextractIndex?wiktextractIndex.lookup({language:q.language,lemma:q.lemma}):{status:"not_supplied",exhaustiveForProjection:false,exhaustiveForCorrespondence:false,candidates:[]};
  const proposedForms=new Set(byWord.get(wordKey(id,q.language,q.lemma))??[]);
  if(text(q.nationalForm))proposedForms.add(q.nationalForm);
  const reviewed=[];
  if(q.lexemeId&&q.senseId)for(const nationalForm of proposedForms){
   const decision=evaluate({...q,nationalForm});
   if(decision.status!=="unsupported"||nationalForm===q.nationalForm)reviewed.push({nationalForm,decision});
  }
  return {elementId:id,familyId:familyId??null,language:q.language,lemma:q.lemma,
    candidates:unique(candidates),historical:historic,native,glemm,wiktextract,reviewed,
    identityProvided:!!q.lexemeId,establishesMembership:false,productionChanged:false};
 }
 return {evaluate,discover,catalog:()=>structuredClone([...catalog.values()])};
}

export function replayEngine(nativeReport,glemmIndex,wiktextractIndex){
 const {unified,report}=completeRegistry();
 const original=json("review-data.json"),metadata=json("documentary-annotations.json").familyMetadata;
 const engine=createCorrespondenceEngine({unified,originalElements:original.elements,metadata,
  projectionData:json("search-projections.json"),baseGraph:json("../historical-analysis-stage-4.3/reviewed-graph.json"),
  archived:archivedBridge(),glemmIndex,wiktextractIndex,recoveredBridge:createRecoveredReadingBridge(unified,report,
    json("../../audit/associative-index-stage-4.4/wiktextract-ru-recovery-receipt.json"),json("../../audit/associative-index-stage-4.2/manual-cross-source-receipt.json"),json("wiktextract-ru-reading-review.json")),...(nativeReport?{nativeIndex:createNativeWordIndex(nativeReport,
    json("../lexical-identity-stage-4.2/corpus-lock.json").etymdb.revision)}:{})});
 return {engine,report};
}

export function auditEngine(nativeReport,glemmIndex,wiktextractIndex){
 const {engine,report}=replayEngine(nativeReport,glemmIndex,wiktextractIndex);
 const records=Object.values(report.registry).flat().map(g=>{
  const q={elementId:g.elementId,language:g.language,lemma:g.lemma,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm};
  const verified=engine.evaluate(q);
  assert.equal(verified.status,g.status);
  const discovered=engine.discover(q);
  assert.equal(discovered.reviewed.find(x=>x.nationalForm===g.nationalForm)?.decision.status,g.status);
  const noIdentity=engine.discover({elementId:q.elementId,language:q.language,lemma:q.lemma});
  assert.equal(noIdentity.reviewed.length,0);
  assert.ok(discovered.candidates.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
  assert.ok(discovered.native.candidates.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
  assert.ok(discovered.glemm.candidates.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
  assert.ok(discovered.wiktextract.candidates.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
  return {elementId:g.elementId,language:g.language,lemma:g.lemma,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm,
   status:g.status,formalOrProjected:discovered.candidates.length,historicalCandidates:discovered.historical.reduce((n,h)=>n+h.candidates.length,0),
   nativeCandidates:discovered.native.candidates.length,glemmCandidates:discovered.glemm.candidates.length,glemmStatus:discovered.glemm.status,wiktextractCandidates:discovered.wiktextract.candidates.length,wiktextractStatus:discovered.wiktextract.status,identitylessDecisions:0};
 });
 return {schema:"interal-stage44-integrated-engine-audit/1",scope:"all exact reviewed development scopes; interface consistency, not independent evaluation",
  counts:report.counts,records:records.length,matching:records.length,identitylessDecisions:0,
  nativeInput:!!nativeReport,glemmInput:glemmIndex?.summary??null,wiktextractInput:wiktextractIndex?.summary??null,recordsDetail:records,productionChanged:false,independentTestUsed:false};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const native=process.argv[3]&&process.argv[3]!=="-"?JSON.parse(readFileSync(process.argv[3],"utf8")):undefined;
 const glemm=process.argv[4]&&process.argv[4]!=="-"?createGlemmLocatorIndex(json("../../audit/associative-index-stage-4.4/glemm-archive-recovery-receipt.json"),readFileSync(new URL("glemm-archive-queries.json",import.meta.url)),readFileSync(process.argv[4])):undefined;
 const wiktextract=process.argv[5]&&process.argv[5]!=="-"?createWiktextractSourceIndex(json("../../audit/associative-index-stage-4.4/wiktextract-ru-recovery-receipt.json"),readFileSync(new URL("wiktextract-ru-queries.json",import.meta.url)),readFileSync(process.argv[5]),json("../../audit/associative-index-stage-4.2/manual-cross-source-receipt.json"),json("wiktextract-ru-reading-review.json")):undefined;
 const report=auditEngine(native,glemm,wiktextract),content=JSON.stringify(report,null,2)+"\n";
 if(process.argv[2])writeFileSync(process.argv[2],content,{flag:"wx"});
 const {recordsDetail,...summary}=report;
 console.log("integrated engine "+JSON.stringify({...summary,reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
