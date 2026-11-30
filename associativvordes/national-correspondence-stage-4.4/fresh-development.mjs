import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {build,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {scopeIdentity} from "../historical-analysis-stage-4.3/identity-bridge.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {createRegistry,scope} from "./registry.mjs";
import {formalCandidates} from "./search.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const fields=["elementId","language","lexemeId","senseId","nationalForm"];
const text=x=>typeof x==="string"&&x.trim().length>0;
const anchorKey=a=>a?stable([a.language,a.form]):null;
export function projectDocumentary(input,base,allowedFamilies){
  const sourceMap=new Map(input.sources.map(s=>[s.id,s]));
  const elements=new Map(input.elements.map(e=>[e.id,e]));
  assert.equal(sourceMap.size,input.sources.length);assert.equal(elements.size,input.elements.length);
  for(const e of elements.values())assert.ok(allowedFamilies.has(e.familyId)&&e.anchor&&e.form);
  for(const row of input.rows){
    assert.ok(elements.has(row.elementId)&&row.evidence.length&&row.evidence.every(s=>sourceMap.has(s)));
    for(const k of ["expected","status","verdict","exclusion","membership","correspondence_status"])assert.ok(!Object.hasOwn(row,k),"Verdict input is forbidden: "+k);
  }
  const observations=input.rows.map(r=>({recordId:r.id,role:"entry",source:"stage4.4-fresh-documentary",resource:input.schema,revision:input.schema,
    language:r.language,original:r.lemma,lemma:r.lemma,pos:r.pos,definition:r.gloss,definitionLanguage:"en",sourceIdentified:false,
    sourceLineage:r.evidence.map(id=>({id,source:sourceMap.get(id).name})),raw:r,locator:r.id,claims:[]}));
  const identity=build(observations),snap=identity.snapshot();
  const records=new Map(snap.records.map(x=>[x.id,x]));
  const byId=new Map(snap.observations.map(o=>[records.get(o.recordId).originalId,o]));
  const reviewRows=input.rows.map(r=>{
    const e=elements.get(r.elementId),o=byId.get(r.id);
    assert.ok(o?.lexemeId&&o?.senseId);
    const ids=scopeIdentity(identity,{language:r.language,form:r.lemma},{lexemeId:o.lexemeId,senseId:o.senseId});
    const row={id:r.id,elementId:r.elementId,language:r.language,lemma:r.lemma,gloss:r.gloss,nationalForm:r.nationalForm,
      lexemeId:ids.lexemeId,senseId:ids.senseId,identityScoped:true,candidateEvidence:r.evidence};
    if(r.uncertainty){
      assert.ok(!r.ancestor&&!r.contrastRationale&&!r.span);
      row.reviewState="incomplete";
      return row;
    }
    if(!r.ancestor){row.reviewState="incomplete";return row}
    if(anchorKey(r.ancestor)!==anchorKey(e.anchor)){
      if(!text(r.contrastRationale)){row.reviewState="incomplete";return row}
      row.contrastHistory={branch:"fresh-contrast:"+anchorKey(r.ancestor),...r.ancestor,evidence:r.evidence};
      row.branchEvidence={scope:scope(row),separateMorphologicalBase:true,rationale:r.contrastRationale,evidence:r.evidence};
      return row;
    }
    row.history=[{...r.ancestor,kind:"etymon",relation:"",evidence:r.evidence}];
    row.routeType="attested_ancestry";row.routeEvidence=r.evidence;
    if(r.span){
      const word=Array.from(r.lemma.normalize("NFC")), [start,end]=r.span;
      assert.equal(word.slice(start,end).join(""),r.nationalForm);
      row.span=r.span;row.surface=r.nationalForm;
      row.parts=[...(start?[["unresolved",word.slice(0,start).join("")]]:[]),["base",r.nationalForm],...(end<word.length?[["unresolved",word.slice(end).join("")]]:[])];
      row.boundaryMode="localized_correspondence";row.morphology=r.evidence;
    }
    const scoped=Object.fromEntries(fields.map(k=>[k,row[k]]));
    row.operationEvidence=r.changes.map(c=>({...c,scope:scoped,phase:"normative"}));
    return row;
  });
  const doc={version:input.schema,elements:input.elements.map(({id,form,kind})=>({id,form,kind})),sources:input.sources,rows:reviewRows,exceptions:[]};
  const registry=createRegistry(doc,base);
  const output=reviewRows.map(r=>({...registry.get(r),formal:formalCandidates(elements.get(r.elementId).form,r.lemma,r.language)}));
  return {output,registry,observations,identityFingerprint:digest(snap)};
}
export function replayFresh(){
  const data=json("fresh-review.json"),controls=json("fresh-controls.json"),dev=json("documentary-annotations.json");
  const allowed=new Set(dev.familyMetadata.rows.map(r=>r.familyId));
  const previous=json("../experimental-stage-3.2/reviewed-cases.json");
  const prior=new Set(previous.rows.filter(r=>r.role==="development_diagnostic").map(r=>stable([r.language,r.lemma])));
  assert.ok(data.rows.every(r=>!prior.has(stable([r.language,r.lemma]))),"New reading repeats a prior development lemma");
  const base=json("../historical-analysis-stage-4.3/reviewed-graph.json");
  const projected=projectDocumentary(data,base,allowed);
  const expected=new Map(controls.map(c=>[c.id,c]));
  assert.equal(expected.size,projected.output.length);
  const records=projected.output.map(r=>({...r,expected:expected.get(r.id).expected,expectedSpan:expected.get(r.id).span}));
  const scores=Object.fromEntries(["formal","historical","hybrid"].map(method=>{
    const pred=r=>method==="formal"?r.formal.length>0:method==="historical"?Boolean(r.historical?.route.paths.length):r.status==="confirmed";
    const known=records.filter(r=>r.expected!=="unresolved"), positives=known.filter(r=>r.expected==="confirmed");
    const tp=positives.filter(pred).length,fp=known.filter(r=>r.expected!=="confirmed"&&pred(r)).length;
    return [method,{tp,fp,fn:positives.length-tp,tn:known.length-positives.length-fp,precision:tp+fp?tp/(tp+fp):null,recall:positives.length?tp/positives.length:null}];
  }));
  const report={schema:"stage44-fresh-results/1",scope:"new editorial development examples in existing development families; documentary consistency, not independent gold",
    total:records.length,matching:records.filter(r=>r.status===r.expected).length,
    localized:records.filter(r=>r.expectedSpan&&stable(r.span)===stable(r.expectedSpan)).length,
    counts:Object.fromEntries(Object.entries(projected.registry.snapshot()).map(([k,v])=>[k,v.length])),
    scores,identityFingerprint:projected.identityFingerprint,inputFingerprint:digest(data),registryFingerprint:projected.registry.registryFingerprint,
    records,productionChanged:false,independentTestUsed:false};
  return {report,projected,data,base,allowed};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  const {report}=replayFresh(),content=JSON.stringify(report,null,2)+"\n";
  if(process.argv[2])writeFileSync(process.argv[2],content,{flag:"wx"});
  const {records,...summary}=report;
  console.log("fresh results "+JSON.stringify({...summary,statuses:records.map(r=>[r.id,r.status,r.expected]),reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
