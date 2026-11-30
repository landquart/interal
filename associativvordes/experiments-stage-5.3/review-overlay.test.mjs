import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {replayNative} from '../semantic-stage-4.6/native.mjs';
import {STATUS} from '../semantic-stage-4.6/engine.mjs';
import {extendReviews,reviewCompiler} from './review-overlay.mjs';
const reviews=JSON.parse(readFileSync(new URL('./source-reviews.json',import.meta.url))).reviews;
test('supplement exact sense, preserve unresolved correspondence and other readings',()=>{
 const before=replayNative(), after=replayNative({graphCompiler:reviewCompiler(reviews)});
 const changed=after.decisions.filter((d,i)=>d.decision.status!==before.decisions[i].decision.status);
 assert.deepEqual(changed.map(d=>d.id),['new:04']);
 assert.equal(changed[0].decision.linguisticStatus,STATUS.admissible);
 assert.equal(changed[0].decision.workingMembership,false);
 assert.equal(changed[0].decision.semantic.proofEdges.length,2);
 const ambiguous=after.decisions.find(d=>d.id==='new:10').decision;
 assert.equal(ambiguous.status,STATUS.unknown);assert.equal(ambiguous.semantic.alternatives.length,1);
});
test('reject changed original hash or sense slot',()=>{
 for(const r of [{...reviews[0],rawSHA256:'0'.repeat(64)},{...reviews[0],senseSlot:1}]){
  assert.throws(()=>replayNative({graphCompiler:d=>{extendReviews(d,[r]);throw Error('unexpected success')}}),/Expected values to be strictly equal/);
 }
});
