import test from "node:test";
import assert from "node:assert/strict";
import {replayNative} from "./native.mjs";
import {STATUS} from "./engine.mjs";
test("native scoped documentary review in all six languages, no cross-sense propagation",()=>{
 const r=replayNative(),m=new Map(r.decisions.map(x=>[x.id,x]));
 assert.equal(r.decisions.length,24);assert.equal(r.readingAlignmentProposals.length,92);assert.equal(r.workingMemberships,0);
 assert.equal(m.get("new:02").q.lexemeId,m.get("new:04").q.lexemeId);
 assert.notEqual(m.get("new:02").q.senseId,m.get("new:04").q.senseId);
 for(const i of ["new:01","new:02","new:03","new:06","new:07","new:08","new:09","new:13","new:14","new:16","new:17","new:18","new:19","new:20","new:21","new:22","new:23","new:24"])assert.equal(m.get(i).decision.status,STATUS.noFrequency,i);
 for(const i of ["new:04","new:05","new:10","new:11","new:15"])assert.equal(m.get(i).decision.status,STATUS.unknown,i);
 assert.equal(m.get("new:12").decision.status,STATUS.negative);
 assert.equal(m.get("new:22").decision.semantic.proofEdges[0].type,"metaphor");
 assert.ok(r.decisions.every(x=>!x.decision.workingMembership));
});
