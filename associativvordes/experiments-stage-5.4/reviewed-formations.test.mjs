import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {reviewCompiler} from '../experiments-stage-5.3/review-overlay.mjs';
import {extendPending} from '../experiments-stage-5.3/completion.mjs';
import {modelClassifier} from './classifier.mjs';
import {hydrateReviewedFormations} from './reviewed-formations.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
test('exact source-reviewed formation bridge: no loss, no sense transfer and no suffix-only classification',async()=>{
 const native=await collectInputs({graphCompiler:reviewCompiler(read('../experiments-stage-5.3/source-reviews.json').reviews)});
 const inputs={...native,linguistic:extendPending(native).linguistic};
 const prior=modelClassifier(inputs,{extend:true,formationBridge:false});
 const extended=modelClassifier(inputs,{extend:true,optimized:true});
 const plain=modelClassifier(inputs,{extend:true});
 const claims=read('./reviewed-formations.json').claims;
 assert.equal(extended.bridgeAdded.length,claims.length);
 assert.equal(extended.bindings.length,prior.bindings.length+claims.length);
 for(const b of prior.bindings)assert.deepEqual(extended.classifier.classify(b),prior.classifier.classify(b));
 for(const r of extended.bridgeAdded){
  const b=extended.bindings.find(b=>b.scope===r.scope),a=extended.classifier.classify(b);
  assert.equal(a.status,'confirmed');assert.equal(a.component.id,r.component);
  assert.ok(a.alternatives.length&&a.alternatives.every(x=>x.complete&&x.chain[0].component===r.component));
  assert.deepEqual(a,plain.classifier.classify(b));
 }
 const first=structuredClone(claims[0]);
 first.factSHA256='0'.repeat(64);
 assert.throws(()=>hydrateReviewedFormations({inputs,claims:[first],supplement:{nodes:[],edges:[],marks:[],evidence:[]},components:[],bindings:[]}),/source fact changed/);
 first.factSHA256=claims[0].factSHA256;first.gloss='different reading';
 assert.throws(()=>hydrateReviewedFormations({inputs,claims:[first],supplement:{nodes:[],edges:[],marks:[],evidence:[]},components:[],bindings:[]}));
});
