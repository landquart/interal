import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,renameSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {createRegistry} from "./registry.mjs";

const read=name=>readFileSync(new URL(name,import.meta.url));
const json=name=>JSON.parse(read(name));
const lock=json("input-lock.json");
const developmentPath="associativvordes/experimental-stage-3.2/reviewed-cases.json";
for(const input of lock.inputs){
  assert.equal(createHash("sha256").update(read("../../"+input.path)).digest("hex"),input.sha256,input.path);
}
assert.ok(lock.inputs.some(x=>x.path===developmentPath));
const cases=json("../experimental-stage-3.2/reviewed-cases.json");
const reviews=json("review-data.json"),controls=json("controls.json");
const registry=createRegistry(reviews,json("../historical-analysis-stage-4.3/reviewed-graph.json"));
const selected=cases.rows.filter(x=>x.role==="development_diagnostic");
assert.equal(new Set(selected.map(x=>x.id)).size,selected.length);
const caseById=new Map(selected.map(x=>[x.id,x]));
const controlById=new Map(controls.cases.map(x=>[x.id,x]));
const reviewBindings=new Map();
for(const row of reviews.rows.filter(r=>r.development)){
  const c=caseById.get(row.development);
  assert.ok(c,"Binding must reference the permitted development slice");
  assert.ok(!reviewBindings.has(c.id),"Ambiguous editorial binding");
  assert.equal(controlById.get(row.id)?.developmentId,c.id);
  assert.equal(c.language,row.language);
  assert.equal(c.lemma,row.lemma);
  assert.equal(c.proposed_correspondence,row.nationalForm);
  reviewBindings.set(c.id,row);
}
// Only explicit links are evaluated. A similar spelling or even identical proposed
// form cannot bind a new reading. Expected labels are never inputs to createRegistry.
const toLabel=status=>status==="confirmed"?"admissible":["deformed","accidental","different_branch"].includes(status)?"inadmissible":"unresolved";
const records=selected.map(x=>{
  assert.ok(["admissible","inadmissible","unresolved"].includes(x.correspondence_status));
  const binding=reviewBindings.get(x.id),decision=binding?registry.get(binding):null;
  return {developmentId:x.id,familyId:x.family_id,language:x.language,lemma:x.lemma,senseKey:x.sense_key,
    proposedForm:x.proposed_correspondence,reference:x.correspondence_status,classes:x.classes,evidenceIds:x.evidence,
    bindingStatus:binding?"exact_editorial_link":"unbound",rowId:binding?.id??null,
    decisionStatus:decision?.status??null,decisionLabel:decision?toLabel(decision.status):null};
});
const summarize=rows=>{
  const known=rows.filter(r=>r.reference!=="unresolved"),linked=rows.filter(r=>r.bindingStatus==="exact_editorial_link");
  const count=label=>rows.filter(r=>r.reference===label).length;
  return {total:rows.length,reference:{admissible:count("admissible"),inadmissible:count("inadmissible"),unresolved:count("unresolved")},
    linked:linked.length,unbound:rows.length-linked.length,knownLabels:known.length,
    knownLinked:known.filter(r=>r.bindingStatus==="exact_editorial_link").length,
    matchingLinked:linked.filter(r=>r.reference!=="unresolved"&&r.reference===r.decisionLabel).length,
    conflictingLinked:linked.filter(r=>r.reference!=="unresolved"&&r.reference!==r.decisionLabel).length,
    positiveDecisionsAvailable:rows.filter(r=>r.reference==="admissible"&&r.decisionLabel==="admissible").length,
    negativeDecisionsAvailable:rows.filter(r=>r.reference==="inadmissible"&&r.decisionLabel==="inadmissible").length,
    unresolvedReferencesWithDecisions:linked.filter(r=>r.reference==="unresolved"&&["admissible","inadmissible"].includes(r.decisionLabel)).length};
}
const report={schema:"interal-stage44-development-coverage/1",scope:"development_diagnostic_only",
  interpretation:"Explicit reviewed identity coverage; unbound records are not predictions or negative labels.",
  overall:summarize(records),byLanguage:Object.fromEntries(["en","de","fr","es","it","ru"].map(lang=>[lang,summarize(records.filter(r=>r.language===lang))])),
  records};
const path=fileURLToPath(new URL("development-coverage.json",import.meta.url));
const content=JSON.stringify(report,null,2)+"\n";
if(process.argv.includes("--write")){
  const tmp=path+"."+process.pid+".tmp";
  writeFileSync(tmp,content,{flag:"wx"});renameSync(tmp,path);
}else assert.equal(readFileSync(path,"utf8"),content,"Development coverage replay changed");
console.log("development coverage",JSON.stringify(report.overall));
