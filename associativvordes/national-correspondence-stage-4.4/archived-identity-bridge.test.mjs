import test from "node:test";
import assert from "node:assert/strict";
import {archivedBridge} from "./archived-identity-bridge.mjs";
const {lookup,summary}=archivedBridge();
const confirmed=summary.diagnostics.filter(x=>x.scopeStatus==="reviewed_exact_reading");
test("archived scope crosswalk reuses exact previously verified Wiktextract senses",()=>{
 assert.equal(summary.records,26);assert.equal(confirmed.length,4);
 assert.equal(summary.scopeNotEstablished,2);assert.equal(summary.identityNotConfirmed,20);
 for(const d of confirmed){
  const r=lookup(d.source);
  assert.notEqual(r.status,"unsupported");
  assert.equal(r.lexemeId,d.target.lexemeId);
  assert.equal(r.senseId,d.target.senseId);
  assert.equal(r.archivedIdentity.sourceLine,d.sourceLine);
  assert.equal(r.establishesMembership,false);
 }
});
test("other senses, broad readings, other elements and changed boundaries cannot inherit decisions",()=>{
 const civic=confirmed.find(x=>x.anchor==="it-civile-civic");
 assert.equal(lookup(civic.source).status,"confirmed");
 assert.equal(lookup({...civic.source,span:[1,4]}).status,"unsupported");
 assert.equal(lookup({...civic.source,elementId:"wrong"}).status,"unsupported");
 assert.equal(lookup({...civic.source,lemma:"other"}).status,"unsupported");
 for(const d of summary.diagnostics.filter(x=>x.scopeStatus!=="reviewed_exact_reading")){
  if(!confirmed.some(c=>JSON.stringify(c.source)===JSON.stringify(d.source)))assert.equal(lookup(d.source).status,"unsupported");
 }
});
