import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {developmentInput,project,replay} from "./expanded-development.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
const {report,expanded,input,ann,base}=replay();
const result=id=>report.records.find(r=>r.id==="et32:case:"+id);
test("all permitted cases receive exact 4.2 observation and sense IDs without merging readings",()=>{
  assert.equal(report.records.length,93);
  assert.equal(new Set(report.records.map(r=>r.identity.lexemeId)).size,93);
  assert.ok(report.records.every(r=>r.identity.lexemeId.startsWith("stage42:lexeme:")&&r.identity.senseId.startsWith("stage42:sense:")));
  assert.ok(report.records.every(r=>r.establishesMembership===false));
  assert.notEqual(result("021").identity.senseId,result("022").identity.senseId);
  assert.notEqual(result("066").identity.senseId,result("067").identity.senseId);
});
test("source labels cannot change predictions or enter the classifier",()=>{
  const doc=JSON.parse(readFileSync(new URL("../experimental-stage-3.2/reviewed-cases.json",import.meta.url)));
  for(const r of doc.rows){r.correspondence_status="admissible";r.membership_status="confirmed";r.reason="injected";}
  assert.deepEqual(developmentInput(doc),input);
  assert.equal(project(developmentInput(doc),ann,base).registry.registryFingerprint,expanded.registry.registryFingerprint);
});
test("attested ancestry is non-immediate and contrasts keep actual branches",()=>{
  const r=result("006");assert.equal(r.status,"confirmed");
  assert.equal(result("005").status,"different_branch");
  assert.ok(result("005").contrastHistory.route.paths.length);
  assert.equal(result("005").route,null);
  assert.equal(result("007").status,"confirmed");
  assert.ok(result("007").route.paths.length);
  assert.equal(result("040").status,"different_branch");
  assert.equal(result("040").observationForm,"son");
  assert.equal(result("040").lemma,"ser");
});
test("unresolved source assertions are not converted into negative or positive labels",()=>{
  for(const id of ["017","025","028"])assert.equal(result(id).status,"unresolved");
  const copy=structuredClone(ann);
  copy.annotations.find(r=>r.id==="et32:case:002").source="en-son";
  assert.throws(()=>project(input,copy,base),/scoped/);
});
test("documented degemination, supine and cross-script correspondence pass without formal veto",()=>{
  assert.equal(result("082").status,"confirmed");
  assert.ok(result("082").transformations.some(x=>x[0]==="degemination"));
  assert.equal(result("006").status,"confirmed");
  assert.equal(result("007").status,"confirmed");
  assert.equal(result("088").status,"confirmed");
  assert.equal(result("088").formalCandidates.length,0);
});
test("replay deterministic and source observations stay separate from production identities",()=>{
  assert.equal(digest(replay().report),digest(report));
  assert.ok(report.records.every(r=>r.lexicalHeadState==="unresolved"||r.identity.heads.length));
  assert.equal(report.productionChanged,false);
  assert.equal(report.independentTestUsed,false);
});

test("correspondence localization never invents affixes for unclassified remainder",()=>{
  const r=expanded.document.rows.find(x=>x.development==="et32:case:030");
  assert.equal(r.boundaryMode,"localized_correspondence");
  assert.deepEqual(r.parts,[["base","son"],["unresolved","ore"]]);
  assert.equal(result("030").status,"confirmed");
  assert.equal(result("082").alignmentDiscovery.normative.status,"unique");
});
