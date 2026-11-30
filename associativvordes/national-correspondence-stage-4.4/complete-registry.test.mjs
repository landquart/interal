import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {completeRegistry,writeAtomic} from "./complete-registry.mjs";
const {unified,report}=completeRegistry();
test("all documentary decisions share one exact-scope registry without identity loss",()=>{
 assert.deepEqual(report.counts,{confirmed:73,rejected:47,pending:7});
 assert.equal(report.sourceDecisions,130);
 assert.equal(report.identityObservations,130);
 assert.equal(report.headsAvailable,0);
 assert.equal(report.conflicts.length,1);
 assert.equal(report.conflicts[0].lemma,"dent");
});
test("registry preserves the pending German homonym and exact scope",()=>{
 const a=report.registry.rejected.find(g=>g.decisions.some(d=>d.id==="fresh:de-regal-right"));
 const b=report.registry.pending.find(g=>g.decisions.some(d=>d.id==="fresh:de-regal-shelf"));
 assert.notEqual(a.senseId,b.senseId);
 assert.equal(unified.lookup(a).status,"different_branch");
 assert.equal(unified.lookup(b).status,"unresolved");
 assert.equal(unified.lookup({...a,senseId:b.senseId}).status,"unsupported");
});
test("deterministic immutable output and replay",()=>{
 const dir=mkdtempSync(join(tmpdir(),"stage44-complete-"));
 try{
  const path=join(dir,"registry.json"),other=join(dir,"second.json");
  assert.equal(writeAtomic(path,report),writeAtomic(other,completeRegistry().report));
  assert.deepEqual(readFileSync(path),readFileSync(other));
  assert.throws(()=>writeAtomic(path,report),/Immutable/);
 }finally{rmSync(dir,{recursive:true,force:true})}
});

test("old editorial IDs remain usable and a changed boundary cannot retrieve permission",()=>{
 const record=report.registry.confirmed.find(g=>g.decisions.some(d=>d.id==="en-script"));
 const old=record.decisions.find(d=>d.id==="en-script");
 assert.equal(unified.lookup(old).status,"confirmed");
 assert.equal(unified.lookup({...old,span:[1,6]}).status,"unsupported");
 assert.equal(unified.lookup({...record,span:[0,5]}).status,"unsupported");
 assert.equal(unified.lookup({...record,lemma:"transcript"}).status,"unsupported");
 assert.equal(unified.lookup({...record,span:[0,6]}).status,"confirmed");
 assert.equal(unified.lookup({...old,senseId:"unreviewed-reading"}).status,"unsupported");
});
