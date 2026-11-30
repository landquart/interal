import test from "node:test";
import assert from "node:assert/strict";
import {replayFresh,projectDocumentary} from "./fresh-development.mjs";
const {report,projected,data,base,allowed}=replayFresh();
test("new scoped source-backed readings in six languages are processed without input verdicts",()=>{
 assert.equal(report.total,13);assert.equal(report.matching,13);assert.equal(report.localized,6);
 assert.deepEqual(report.counts,{confirmed:6,rejected:6,pending:1});
 assert.ok(report.records.every(r=>r.establishesMembership===false));
 assert.ok(report.records.filter(r=>r.status==="different_branch").every(r=>r.contrastHistory.route.paths.length&&r.branchEvidence));
});
test("two German homonyms stay distinct; absence of source certainty cannot inherit a negative verdict",()=>{
 const a=report.records.find(r=>r.id==="fresh:de-regal-right"),b=report.records.find(r=>r.id==="fresh:de-regal-shelf");
 assert.notEqual(a.senseId,b.senseId);assert.equal(a.status,"different_branch");assert.equal(b.status,"unresolved");
 assert.equal(projected.registry.get({...a,senseId:b.senseId}).status,"unsupported");
});
test("a missing reviewed contrast or local transformation leaves the reading unconfirmed",()=>{
 const d=structuredClone(data);delete d.rows.find(r=>r.id==="fresh:es-salto").contrastRationale;
 d.rows.find(r=>r.id==="fresh:de-regel").changes=[];
 const res=projectDocumentary(d,base,allowed).output;
 assert.equal(res.find(r=>r.id==="fresh:es-salto").status,"unresolved");
 assert.equal(res.find(r=>r.id==="fresh:de-regel").status,"unresolved");
});
test("control verdict injection and sources outside permitted families fail closed",()=>{
 const d=structuredClone(data);d.rows[0].expected="confirmed";
 assert.throws(()=>projectDocumentary(d,base,allowed),/Verdict input/);
 assert.throws(()=>projectDocumentary(data,base,new Set()),/assert/);
});
