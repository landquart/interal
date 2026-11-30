import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {fileURLToPath,pathToFileURL} from "node:url";
import {build,adaptDevelopment,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {scopeIdentity} from "../historical-analysis-stage-4.3/identity-bridge.mjs";
import {compileGraph,digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {createRegistry} from "./registry.mjs";
import {formalCandidates} from "./search.mjs";

const read=n=>readFileSync(new URL(n,import.meta.url));
const json=n=>JSON.parse(read(n));
const normativeIds={ag:"root:interal:ager:act",aud:"root:interal:audir:hear",
  regul:"root:interal:regular:regulate",manu:"root:interal:manu:hand"};
const letters=s=>Array.from(s.normalize("NFC"));
const same=(a,b)=>stable(a)===stable(b);
const sourceId=s=>"stage32:dictionary:"+s;

// Only the hypothesis and the source-observation fields are admitted here.
// Membership, correspondence verdict, reason and difficulty never reach the classifier.
export function developmentInput(doc){
  return {version:doc.version,sources:doc.sources,rows:doc.rows.filter(r=>r.role==="development_diagnostic").map(r=>({
    role:r.role,id:r.id,family_id:r.family_id,language:r.language,lemma:r.lemma,pos:r.pos,
    sense:r.sense,sense_key:r.sense_key,proposed_correspondence:r.proposed_correspondence,
    ...(r.surface_form?{surface_form:r.surface_form}:{}),etymological_path:r.etymological_path,
    morphological_analysis:r.morphological_analysis,evidence:r.evidence
  }))};
}

// This is an evidence-scoped editor-reviewed alignment inventory, not a set of
// replacement rules. Each nonliteral operation is bound to the exact row and article.
// Unknown alignments stay pending. No Levenshtein result can create an operation.
const changed={
  "et32:case:006":[["retain","ta","ta"],["derived_stem","g","ct",[[0,0]]]],
  "et32:case:007":[["retain","a","a"],["supine","g","ct",[[0,0]]]],
  "et32:case:069":[["retain","man","man"],["vowel_alternation","u","i",[]]],
  "et32:case:078":[["retain","mor","mor"],["derived_stem","","t",[]]],
  "et32:case:082":[["retain","fe","fe"],["degemination","rr","r",[[0,0],[1,0]]]],
  "et32:case:060":[["orthography","s","с",[[0,0]]],["orthography","o","о",[]],["orthography","n","н",[[0,0]]]],
  "et32:case:061":[["orthography","s","с",[[0,0]]],["orthography","o","о",[]],["orthography","n","н",[[0,0]]]],
  "et32:case:062":[["orthography","s","с",[[0,0]]],["orthography","o","о",[]],["orthography","n","н",[[0,0]]]],
  "et32:case:064":[["orthography","p","п",[[0,0]]],["orthography","a","а",[]],["orthography","n","н",[[0,0]]]],
  "et32:case:074":[["orthography","s","с",[[0,0]]],["orthography","a","а",[]],["orthography","l","л",[[0,0]]]],
  "et32:case:088":[["orthography","v","в",[[0,0]]],["orthography","o","о",[]],["orthography","c","к",[[0,0]]]]
};
function operationAssertions(row,root,ref,scope){
  const form=row.proposed_correspondence;
  if(root===form)return [];
  const ops=changed[row.id];
  if(!ops)return undefined;
  assert.equal(ops.map(o=>o[1]).join(""),root,"reviewed normative alignment");
  assert.equal(ops.map(o=>o[2]).join(""),form,"reviewed national alignment");
  let i=0,j=0;
  const assertions=[];
  for(const [type,a,b,pairs] of ops){
    if(type!=="retain")assertions.push({type,before:a,after:b,reflexes:pairs,at:[i,j],scope,
      phase:"normative",evidenceId:ref,context:row.morphological_analysis,unit:Math.max(letters(a).length,letters(b).length)>1?"cluster":"sound"});
    i+=letters(a).length;j+=letters(b).length;
  }
  return assertions;
}

function caseRealization(form,surface,language,ref){
  if(form===surface)return undefined;
  const a=letters(form),b=letters(surface);
  assert.equal(a.length,b.length);
  assert.equal(form.toLocaleLowerCase(language),surface.toLocaleLowerCase(language));
  return a.map((c,i)=>c===b[i]?["retain",c,c]:
    ["orthography",c,b[i],ref,/^[aeiouyаеёиоуыэюя]$/iu.test(c)?[]:[[0,0]]]);
}

export function project(input,annotations,base,identityRegistry=null){
  assert.equal(annotations.schema,"interal-stage44-documentary-annotations/1");
  const rows=input.rows;
  assert.ok(rows.every(r=>r.role==="development_diagnostic"));
  assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
  const review=new Map(annotations.annotations.map(x=>[x.id,x]));
  assert.equal(review.size,annotations.annotations.length);
  assert.equal(review.size,rows.length);
  const identities=identityRegistry??build(rows.map(r=>adaptDevelopment(r,input.version,input.sources)));
  const snap=identities.snapshot(),records=new Map(snap.records.map(r=>[r.id,r]));
  const matches=new Map();
  for(const obs of snap.observations){
    const r=records.get(obs.recordId);
    if(r?.source!=="stage3.2-review"||r.resource!==input.version||r.revision!==input.version)continue;
    assert.ok(!matches.has(r.originalId),"ambiguous observation in development namespace");
    matches.set(r.originalId,obs);
  }
  const elements=new Map(),sources=new Map(),reviewRows=[],scopeRows=[];
  const familyMeta=new Map(annotations.familyMetadata.rows.map(x=>[x.familyId,x]));
  assert.equal(familyMeta.size,annotations.familyMetadata.rows.length);
  function source(k){
    const v=input.sources[k];
    assert.ok(v&&v.fact&&v.url&&v.locator&&v.edition&&v.publisher,"missing archived dictionary assertion");
    const id=sourceId(k);
    sources.set(id,{id,name:v.publisher,version:v.edition,locator:v.article+"; "+v.locator,url:v.url,summary:v.fact,
      dependencyGroup:v.dependency_group,originalBytesSHA256:v.source_bytes_sha256??null,sourceReceipt:v.receipt_status??null});
    return id;
  }
  for(const row of rows){
    const a=review.get(row.id);
    assert.ok(a&&row.evidence.includes(a.source),"source must be scoped to original lexical reading");
    const meta=familyMeta.get(row.family_id);
    assert.ok(meta?.form&&meta.reportedKind==="root"&&annotations.branches[meta.form],"unmapped development family");
    const root=meta.form,elementId=normativeIds[root]??meta.elementId;
    elements.set(elementId,{id:elementId,kind:"root",form:root});
    const ids=matches.get(row.id);
    assert.ok(ids?.lexemeId&&ids?.senseId,"exact 4.2 observation/sense required");
    const identity=scopeIdentity(identities,{language:row.language,form:row.lemma},{lexemeId:ids.lexemeId,senseId:ids.senseId});
    const raw=records.get(ids.recordId).raw;
    // Do not bind a recycled record ID with modified gloss or different lexical branch.
    for(const k of ["id","language","lemma","pos","sense","sense_key","etymological_path"]){
      assert.equal(raw[k],row[k],"identity source row mismatch: "+k);
    }
    const refs=row.evidence.map(source),ref=source(a.source);
    const branch=a.branch===null?null:annotations.branches[a.branch];
    assert.ok(a.branch===null||branch,"unknown annotated branch");
    const branchMatches=a.branch===root;
    const r={id:"stage44:development:"+row.id,elementId,language:row.language,lemma:row.lemma,
      lexemeId:identity.lexemeId,senseId:identity.senseId,gloss:row.sense,
      nationalForm:row.proposed_correspondence,development:row.id};
    let boundary=null;
    if(a.start!==null){
      assert.ok(Number.isSafeInteger(a.start)&&a.start>=0);
      const word=letters(row.lemma),len=letters(r.nationalForm).length;
      const end=a.start+len,surface=word.slice(a.start,end).join("");
      if(surface.toLocaleLowerCase(row.language)===r.nationalForm.toLocaleLowerCase(row.language)&&end<=word.length){
        r.span=[a.start,end];r.surface=surface;r.realization=caseRealization(r.nationalForm,surface,row.language,ref);
        if(r.realization===undefined)delete r.realization;
        r.parts=[...(a.start?[["unresolved",word.slice(0,a.start).join("")]]:[]),["base",surface],
          ...(end<word.length?[["unresolved",word.slice(end).join("")]]:[])];
        r.boundaryMode="localized_correspondence";
        r.morphology=refs;boundary=r.span;
      }
    }
    if(branchMatches){
      r.history=[{language:branch[0],form:branch[1],relation:"",evidence:refs,kind:"etymon"}];
      r.routeType="attested_ancestry";r.routeEvidence=refs;
      const scope=Object.fromEntries(["elementId","language","lexemeId","senseId","nationalForm"].map(k=>[k,r[k]]));
      const assertions=operationAssertions(row,root,ref,scope);if(assertions!==undefined)r.operationEvidence=assertions;
    }else if(branch){
      r.contrastHistory={branch:"stage44:documentary-branch:"+a.branch,language:branch[0],form:branch[1],evidence:refs};
      r.exclusion={kind:"different_branch",reason:"The cited reading belongs to a different documented morphological branch; this does not assert absence of deeper common ancestry.",evidence:refs};
    }else r.reviewState="incomplete";
    reviewRows.push(r);
    scopeRows.push({id:row.id,rowId:r.id,familyId:row.family_id,identity,observationId:ids.id,
      lexicalHeadState:identity.heads.length?"reviewed":"unresolved",normativeId:elementId,
      normativeScope:normativeIds[root]?"stage4.1":"stage1.1_reported_element",
      proposedForm:r.nationalForm,observationForm:row.surface_form??row.lemma,
      sourceRefs:refs,documentedBranch:a.branch,ancestor:branch??null,
      historicalNote:row.etymological_path,morphologicalNote:row.morphological_analysis,
      editorialBoundary:boundary,documentedReference:ref});
  }
  const doc={version:"stage44-expanded-documentary-v1",elements:[...elements.values()],sources:[...sources.values()],rows:reviewRows,exceptions:[]};
  const registry=createRegistry(doc,base);
  const out=scopeRows.map((s,i)=>{
    const row=reviewRows[i],d=registry.get(row);
    const candidates=formalCandidates(d.normativeForm,s.observationForm,row.language);
    return {...s,language:row.language,lemma:row.lemma,sense:row.gloss,status:d.status,reason:d.reason,
      checks:d.checks,span:d.span,transformations:d.transformations,surfaceRealization:d.surfaceRealization,
      alignmentDiscovery:d.alignmentDiscovery??null,
      route:d.historical?.route??null,contrastHistory:d.contrastHistory??null,
      evidence:d.evidence,formalCandidates:candidates,
      predictions:{formal:candidates.length>0,morphology:d.checks.localizable,historical:!!d.historical?.route.paths.length,hybrid:d.status==="confirmed"},
      establishesMembership:false};
  });
  return {registry,document:doc,records:out,identityFingerprint:digest(snap),graphFingerprint:registry.graphFingerprint};
}

export function score(records,reference){
  const byId=new Map(reference.map(r=>[r.id,r]));
  const labeled=records.filter(r=>["admissible","inadmissible"].includes(byId.get(r.id)?.correspondence_status));
  const methods={};
  for(const m of ["formal","morphology","historical","hybrid"]){
    const tp=labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible"&&r.predictions[m]).length;
    const fp=labeled.filter(r=>byId.get(r.id).correspondence_status==="inadmissible"&&r.predictions[m]).length;
    const positives=labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible").length;
    const negatives=labeled.length-positives;
    const fn=positives-tp,tn=negatives-fp;
    const decided=m==="hybrid"?labeled.filter(r=>["confirmed","different_branch","accidental","deformed"].includes(r.status)).length:labeled.length;
    methods[m]={tp,fp,fn,tn: m==="hybrid"?labeled.filter(r=>byId.get(r.id).correspondence_status==="inadmissible"&&["different_branch","accidental","deformed"].includes(r.status)).length:tn,
      precision:tp+fp?tp/(tp+fp):null,recall:positives?tp/positives:null,
      decisionCoverage:labeled.length?decided/labeled.length:null,abstained:labeled.length-decided};
  }
  return {total:records.length,labeled:labeled.length,unresolvedReference:records.length-labeled.length,
    statuses:records.reduce((m,r)=>(m[r.status]=(m[r.status]??0)+1,m),{}),methods,
    localizedPositive:labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible"&&r.checks.localizable&&same(r.span,r.editorialBoundary)).length,
    positiveReference:labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible").length,
    allomorphs:{reference:new Set(labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible").map(r=>r.familyId+"|"+r.proposedForm)).size,
      confirmed:new Set(labeled.filter(r=>byId.get(r.id).correspondence_status==="admissible"&&r.status==="confirmed").map(r=>r.familyId+"|"+r.proposedForm)).size}};
}

export function replay(){
  const lock=json("input-lock.json");
  for(const x of lock.inputs)assert.equal(createHash("sha256").update(read("../../"+x.path)).digest("hex"),x.sha256,x.path);
  const source=json("../experimental-stage-3.2/reviewed-cases.json");
  const ann=json("documentary-annotations.json"),base=json("../historical-analysis-stage-4.3/reviewed-graph.json");
  const input=developmentInput(source);
  const expanded=project(input,ann,base);
  const reference=source.rows.filter(r=>r.role==="development_diagnostic");
  const records=expanded.records;
  const report={schema:"interal-stage44-expanded-results/1",scope:"known development only; shared documentary sources, not independent gold",
    sourceLockDigest:digest(lock),annotationDigest:digest(ann),identityFingerprint:expanded.identityFingerprint,
    graphFingerprint:expanded.graphFingerprint,registryFingerprint:expanded.registry.registryFingerprint,
    overall:score(records,reference),byLanguage:Object.fromEntries(["en","de","fr","es","it","ru"].map(lang=>[lang,score(records.filter(r=>r.language===lang),reference)])),
    byClass:Object.fromEntries([...new Set(reference.flatMap(r=>r.classes))].sort((a,b)=>a-b).map(k=>[k,score(records.filter(r=>reference.find(x=>x.id===r.id).classes.includes(k)),reference)])),
    records:records.map(r=>({...r,reference:reference.find(x=>x.id===r.id).correspondence_status})),
    productionChanged:false,independentTestUsed:false};
  return {report,expanded,input,ann,base};
}
if(process.argv[1]&&pathToFileURL(fileURLToPath(new URL(import.meta.url))).href===pathToFileURL(process.argv[1]).href){
  const {report}=replay();
  const content=JSON.stringify(report,null,2)+"\n";
  if(process.argv[2])writeFileSync(process.argv[2],content,{flag:"wx"});
  console.log("expanded results "+JSON.stringify({overall:report.overall,byLanguage:report.byLanguage,
    statusRows:report.records.map(r=>[r.id,r.status,r.reference]),reportSHA256:createHash("sha256").update(content).digest("hex"),
    annotationDigest:report.annotationDigest,identityFingerprint:report.identityFingerprint,graphFingerprint:report.graphFingerprint}));
}
