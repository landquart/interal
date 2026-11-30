import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {build,adaptDevelopment,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {scopeIdentity} from "../historical-analysis-stage-4.3/identity-bridge.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {createRegistry} from "./registry.mjs";
import {developmentInput,project} from "./expanded-development.mjs";
import {projectDocumentary} from "./fresh-development.mjs";

const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const mappings=[
 {old:"en-act",development:"et32:case:007",reason:"Both dictionary controls identify the English noun in the deed/performed act reading."},
 {old:"en-dental",development:"et32:case:018",reason:"Both controls identify the adjective pertaining to teeth, not the indentation noun."},
 {old:"en-dent-indent",development:"et32:case:017",reason:"Both controls identify the noun depression/indentation left by pressure or impact. Their correspondence verdicts differ; identity does not resolve that conflict."}
];
// Explicit scoped element crosswalks. Do not equate arbitrary elements by spelling.
const elementAliases={"stage44:element:dent":"et11:element:dent","stage44:element:ped":"et11:element:ped"};
const element=id=>elementAliases[id]??id;
const terminal=new Set(["confirmed","deformed","accidental","different_branch"]);
const pairKey=(a,b)=>stable([a,b]);
const scopeKey=r=>stable([element(r.elementId),r.language,r.lexemeId,r.senseId,r.nationalForm]);

function observationMap(registry){
  const snapshot=registry.snapshot(),records=new Map(snapshot.records.map(r=>[r.id,r]));
  return new Map(snapshot.observations.map(o=>{
    const r=records.get(o.recordId);
    return [pairKey(r.source,r.originalId),o];
  }));
}
function originalObservation(row,document){
  const refs=[...(row.morphology??[]),...(row.routeEvidence??[]),...(row.history??[]).flatMap(h=>h.evidence??[]),
    ...(row.exclusion?.evidence??[]),...(row.functional?.evidence??[])];
  return {recordId:row.id,role:"entry",source:"stage4.4-review",resource:document.version,revision:document.version,
    language:row.language,original:row.lemma,lemma:row.lemma,pos:null,definition:row.gloss,definitionLanguage:"en",
    sourceIdentified:false,sourceLineage:[...new Set(refs)].map(id=>({id,source:document.sources.find(s=>s.id===id)?.name??null})),
    raw:row,locator:row.id,claims:[]};
}

export function createUnifiedRegistry(input,annotations,base,original,controls,{additionalObservations=[],additionalDecisions=[],heads=[],relations=[],documentaryInputs=[]}={}){
  const rows=new Map(input.rows.map(r=>[r.id,r])),oldRows=new Map(original.rows.map(r=>[r.id,r]));
  const controlMap=new Map(controls.cases.map(r=>[r.id,r]));
  const allowedFamilies=new Set(annotations.familyMetadata.rows.map(r=>r.familyId));
  const additionalDocuments=documentaryInputs.map(doc=>projectDocumentary(doc,base,allowedFamilies));
  const observations=[...input.rows.map(r=>adaptDevelopment(r,input.version,input.sources)),
    ...original.rows.map(r=>originalObservation(r,original)),...additionalDocuments.flatMap(x=>x.observations),...additionalObservations];
  const initial=build(observations),obs=observationMap(initial),decisions=[],canonical=new Map();
  for(const m of mappings){
    const a=oldRows.get(m.old),b=rows.get(m.development);
    assert.ok(a&&b&&a.development===b.id&&controlMap.get(a.id)?.developmentId===b.id);
    assert.equal(a.language,b.language);assert.equal(a.lemma,b.lemma);assert.equal(a.nationalForm,b.proposed_correspondence);
    const x=obs.get(pairKey("stage4.4-review",a.id)),y=obs.get(pairKey("stage3.2-review",b.id));
    assert.ok(x?.lexemeId&&x?.senseId&&y?.lexemeId&&y?.senseId);
    const common={reviewer:"Stage 4.4 documentary identity crosswalk",rationale:m.reason,evidenceIds:[x.evidenceId,y.evidenceId]};
    decisions.push({id:"stage44:crosswalk:lexeme:"+a.id,type:"same_lexeme",a:x.lexemeId,b:y.lexemeId,...common},
      {id:"stage44:crosswalk:sense:"+a.id,type:"same_sense",a:x.senseId,b:y.senseId,...common});
    canonical.set(pairKey(x.lexemeId,x.senseId),{lexemeId:y.lexemeId,senseId:y.senseId});
  }
  const identities=build(observations,[...decisions,...additionalDecisions],heads,relations);
  for(const m of mappings){
    const x=obs.get(pairKey("stage4.4-review",m.old)),y=obs.get(pairKey("stage3.2-review",m.development));
    assert.equal(identities.compareLexemes(x.lexemeId,y.lexemeId).status,"same");
    assert.equal(identities.compareSenses(x.senseId,y.senseId).status,"same");
  }
  const expanded=project(input,annotations,base,identities);
  const oldRegistry=createRegistry(original,base);
  const groups=new Map(),exactKeys=new Map();
  function add(record,identity,kind){
    const unified=canonical.get(pairKey(identity.lexemeId,identity.senseId))??identity;
    const key=scopeKey({...record,...unified});
    const oldKey=scopeKey({...record,...identity});
    const previous=exactKeys.get(oldKey);if(previous&&previous!==key)throw Error("Conflicting exact scope crosswalk");
    exactKeys.set(oldKey,key);
    // Preserve the explicitly paired pre-4.2 editorial identifiers. The source
    // observation was created from this exact row, not a homograph search.
    if(kind==="original-4.4"){
      const editorialKey=scopeKey(record),old=exactKeys.get(editorialKey);
      if(old&&old!==key)throw Error("Conflicting original correspondence ID");
      exactKeys.set(editorialKey,key);
    }
    if(!groups.has(key))groups.set(key,{elementId:element(record.elementId),language:record.language,
      lexemeId:unified.lexemeId,senseId:unified.senseId,nationalForm:record.nationalForm,
      lemma:record.lemma,identityAliases:[],decisions:[]});
    const group=groups.get(key);
    group.identityAliases.push({lexemeId:identity.lexemeId,senseId:identity.senseId,source:kind,originalElementId:record.elementId});
    group.decisions.push({...record,source:kind,identity});
  }
  for(const r of expanded.records){
    add({...r,elementId:r.normativeId,nationalForm:r.proposedForm},r.identity,"development-3.2");
  }
  for(const row of original.rows){
    const o=obs.get(pairKey("stage4.4-review",row.id));
    const identity=scopeIdentity(identities,{language:row.language,form:row.lemma},{lexemeId:o.lexemeId,senseId:o.senseId});
    add(oldRegistry.get(row),identity,"original-4.4");
  }
  for(const doc of additionalDocuments)for(const r of doc.output){
    const identity=scopeIdentity(identities,{language:r.language,form:r.lemma},{lexemeId:r.lexemeId,senseId:r.senseId});
    add(r,identity,"additional-documentary");
  }
  const finalized=new Map();
  for(const [key,g] of groups){
    const states=[...new Set(g.decisions.map(d=>d.status))];
    const accepted=states.includes("confirmed"),excluded=states.some(s=>terminal.has(s)&&s!=="confirmed");
    let status,reason;
    if(states.length===1){status=states[0];reason="consistent_scoped_decisions";}
    else if(accepted&&excluded||states.some(s=>!terminal.has(s))){status="unresolved";reason="conflicting_or_incomplete_scoped_decisions";}
    else{status=excluded?"rejected":"unresolved";reason="multiple_exclusion_reasons";}
    finalized.set(key,{...g,status,reason,heads:identities.heads(g.lexemeId,g.senseId),establishesMembership:false});
  }
  function requestedSpanMatches(group,query){
    if(!Object.hasOwn(query,"span"))return true;
    const spans=new Set(group.decisions.map(d=>stable(d.span??null)));
    return spans.size===1&&spans.has(stable(query.span));
  }
  function lookup(query){
    if(!["elementId","language","lexemeId","senseId","nationalForm"].every(k=>typeof query[k]==="string"&&query[k].length))
      throw Error("Exact correspondence scope required");
    const direct=exactKeys.get(scopeKey(query))??scopeKey(query);
    const result=finalized.get(direct);
    if(result){
      if((!query.lemma||query.lemma===result.lemma)&&requestedSpanMatches(result,query))return structuredClone(result);
      return {status:"unsupported",reason:"exact_scope_lemma_or_boundary_mismatch",establishesMembership:false};
    }
    // Cross-source alignment is possible only through explicit stage 4.2 review
    // decisions, never via spelling, shared gloss or a lexical head alone.
    const snapshot=identities.snapshot();
    if(!snapshot.lexemes.some(x=>x.id===query.lexemeId)||!snapshot.senses.some(s=>s.id===query.senseId&&s.lexemeId===query.lexemeId))
      return {status:"unsupported",reason:"unreviewed_exact_identity",establishesMembership:false};
    const matches=[...finalized.values()].filter(g=>g.elementId===element(query.elementId)&&g.language===query.language&&
      g.nationalForm===query.nationalForm&&(!query.lemma||query.lemma===g.lemma)&&requestedSpanMatches(g,query)&&g.identityAliases.some(a=>
      identities.compareLexemes(a.lexemeId,query.lexemeId).status==="same"&&identities.compareSenses(a.senseId,query.senseId).status==="same"));
    if(matches.length===1)return structuredClone(matches[0]);
    return {status:matches.length?"unresolved":"unsupported",reason:matches.length?"ambiguous_reviewed_crosswalk":"unreviewed_exact_identity",
      matches:matches.map(g=>[g.lexemeId,g.senseId]),establishesMembership:false};
  }
  function snapshot(){
    const out={confirmed:[],rejected:[],pending:[]};
    for(const g of finalized.values())out[g.status==="confirmed"?"confirmed":terminal.has(g.status)||g.status==="rejected"?"rejected":"pending"].push(g);
    return structuredClone(out);
  }
  return {lookup,snapshot,identities,identityCrosswalk:decisions,elementAliases,expanded,originalRegistry:oldRegistry};
}
export function replayUnified(options={}){
  const input=developmentInput(json("../experimental-stage-3.2/reviewed-cases.json"));
  const unified=createUnifiedRegistry(input,json("documentary-annotations.json"),json("../historical-analysis-stage-4.3/reviewed-graph.json"),json("review-data.json"),json("controls.json"),options);
  const registry=unified.snapshot(),identity=unified.identities.snapshot();
  const report={schema:"interal-stage44-unified/1",scope:"documentary development only",
    counts:Object.fromEntries(Object.entries(registry).map(([k,v])=>[k,v.length])),
    sourceDecisions:Object.values(registry).flat().reduce((s,r)=>s+r.decisions.length,0),
    identityObservations:identity.observations.length,explicitIdentityCrosswalks:unified.identityCrosswalk,
    elementAliases:unified.elementAliases,identityFingerprint:digest(identity),
    headsAvailable:Object.values(registry).flat().filter(r=>r.heads.some(h=>h.status==="confirmed")).length,
    conflicts:registry.pending.filter(r=>r.decisions.length>1).map(r=>({lemma:r.lemma,status:r.status,
      reason:r.reason,decisions:r.decisions.map(d=>({id:d.id,status:d.status,source:d.source}))})),
    registry,productionChanged:false,independentTestUsed:false};
  return {unified,report};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  const {report}=replayUnified();
  const content=JSON.stringify(report,null,2)+"\n";
  if(process.argv[2])writeFileSync(process.argv[2],content,{flag:"wx"});
  const {registry,...summary}=report;
  console.log("unified results "+JSON.stringify({...summary,reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
