import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createRecoveredReadingBridge,validateRecoveryReceipt,createWiktextractSourceIndex} from "./wiktextract-recovery.mjs";
import {completeRegistry} from "./complete-registry.mjs";
import {replayEngine} from "./correspondence-engine.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const receipt=json("../../audit/associative-index-stage-4.4/wiktextract-ru-recovery-receipt.json"),prior=json("../../audit/associative-index-stage-4.2/manual-cross-source-receipt.json"),review=json("wiktextract-ru-reading-review.json");
const {unified,report}=completeRegistry();
test("recovered original snapshot is bound to the exact earlier reviewed source IDs and hashes",()=>{
 assert.equal(validateRecoveryReceipt(receipt,prior,review),true);
 assert.equal(receipt.archivedRows.length,12);assert.equal(receipt.archivedReviewSenseSlots,23);
 assert.equal(receipt.selectedRecords,134);assert.equal(receipt.selectedLexicalSenses,327);
 const wrong=structuredClone(receipt);wrong.archivedRows[0].rawSHA256="0".repeat(64);
 assert.throws(()=>validateRecoveryReceipt(wrong,prior,review));
 assert.throws(()=>createWiktextractSourceIndex(receipt,Buffer.from("[]"),Buffer.from("{}"),prior,review));
});
test("fourteen explicitly reviewed source readings resolve only their existing exact correspondence scope",()=>{
 const bridge=createRecoveredReadingBridge(unified,report,receipt,prior,review);
 const {engine}=replayEngine();
 assert.equal(bridge.summary.reviewedExactScopes,14);
 for(const a of bridge.reviewedScopes()){
  const q={...a.source,lemma:a.lemma};
  const expected=unified.lookup(a.target);
  const d=bridge.lookup(q);assert.equal(d.status,expected.status);assert.notEqual(d.status,"unsupported");
  assert.equal(d.establishesMembership,false);assert.equal(d.senseId,a.target.senseId);
  assert.equal(engine.evaluate(q).status,expected.status);
  assert.equal(engine.evaluate({...q,senseId:"unreviewed"}).status,"unsupported");
  assert.equal(engine.evaluate({...q,nationalForm:q.nationalForm+"x"}).status,"unsupported");
  assert.equal(bridge.lookup({...q,lemma:"wrong"}).status,"unsupported");
  assert.equal(engine.discover(q).reviewed.find(r=>r.nationalForm===q.nationalForm)?.decision.status,expected.status);
  assert.equal(engine.discover({elementId:q.elementId,language:q.language,lemma:q.lemma}).reviewed.length,0);
 }
});
