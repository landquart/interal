import test from "node:test";
import assert from "node:assert/strict";
import {run,compileDevelopment} from "./development.mjs";
import {STATUS,scopeKey} from "./engine.mjs";
test("archived 3.2 and 4.4 exact reading replay; no working membership or A invented",()=>{
 const r=run();assert.equal(r.sourceRows,130);assert.equal(r.exactScopes,127);assert.equal(r.cases.length,93);assert.equal(r.workingMemberships,0);assert.equal(r.associationAvailable,0);
 assert.equal(r.metrics.hybrid.fp,0);assert.equal(r.metrics.hybrid.positive,54);
 assert.ok(r.decisions.every(d=>!d.establishesMembership&&d.association.nominalA===null&&d.association.A[0]===0&&d.association.A[1]===100));
 for(const id of ["et32:case:019","et32:case:090","et32:case:091","et32:case:092"]){const c=r.cases.find(x=>x.id===id);assert.equal(c.predictions.semantic_graph,"positive");assert.notEqual(c.predictions.hybrid,"positive")}
 const sonnet=r.cases.find(c=>c.id==="et32:case:002");assert.equal(sonnet.predictions.hybrid,"positive");
});
test("homonyms and unregistered scopes never gain permission by spelling",()=>{
 const c=compileDevelopment();
 const a=c.byId.get("et32:case:021").q,b=c.byId.get("et32:case:022").q;assert.notEqual(scopeKey(a),scopeKey(b));
 assert.equal(c.engine.evaluate({...a,senseId:"unknown"}).status,STATUS.unknown);
 assert.equal(c.engine.evaluate({...a,familyId:"unknown"}).status,STATUS.unknown);
 const script=c.byId.get("en-script").q;assert.equal(script.familyId,null);assert.ok(script.unregisteredScopeId);
 assert.equal(c.engine.evaluate(c.byId.get("en-script-generic").q).status,STATUS.unknown);
});
