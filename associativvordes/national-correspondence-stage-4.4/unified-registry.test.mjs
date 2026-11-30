import test from "node:test";
import assert from "node:assert/strict";
import {replayUnified} from "./unified-registry.mjs";
const {unified,report}=replayUnified();
test("unified registry preserves all input decisions and exact identity links",()=>{
  assert.equal(report.sourceDecisions,117);
  assert.equal(report.identityObservations,117);
  assert.equal(report.explicitIdentityCrosswalks.length,6);
  assert.deepEqual(report.counts,{confirmed:67,rejected:41,pending:6});
  const all=Object.values(report.registry).flat();
  assert.ok(all.every(x=>x.establishesMembership===false));
  assert.equal(all.filter(x=>x.decisions.length===2).length,3);
  assert.equal(report.headsAvailable,0);
});
test("conflicting dent decisions remain held without modifying the original benchmark",()=>{
  const dent=report.registry.pending.find(x=>x.lemma==="dent"&&x.decisions.length===2);
  assert.equal(dent.status,"unresolved");
  assert.deepEqual(new Set(dent.decisions.map(x=>x.status)),new Set(["accidental","unresolved"]));
  for(const a of dent.identityAliases){
    assert.equal(unified.lookup({...dent,...a,elementId:a.originalElementId}).status,"unresolved");
  }
});
test("same written form in unrelated lexical scopes cannot transfer permission",()=>{
  const manual=report.registry.confirmed.filter(x=>x.lemma==="manual");
  assert.equal(manual.length,2);
  assert.notEqual(manual[0].senseId,manual[1].senseId);
  assert.equal(unified.lookup({...manual[0],senseId:"unknown"}).status,"unsupported");
});
