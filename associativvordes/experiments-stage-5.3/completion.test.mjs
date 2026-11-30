import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {extendPending,attachAssociationRequests,arithmeticAudit} from './completion.mjs';
import {reviewCompiler} from './review-overlay.mjs';
import {STATUS,scopeKey} from '../semantic-stage-4.6/engine.mjs';
const json=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
test('exact reviewed readings add documentary support without changing other scopes',async()=>{
 const input=await collectInputs({graphCompiler:reviewCompiler(json('./source-reviews.json').reviews)});
 const result=extendPending(input);
 assert.equal(result.transitions.length,2);
 for(const t of result.transitions){assert.equal(t.before.status,STATUS.unknown);assert.equal(t.after.linguisticStatus,STATUS.admissible);assert.equal(t.after.workingMembership,false);assert.equal(t.after.identity.canonicalAliasCreated,false);}
 const changed=new Set(result.transitions.map(x=>x.scope));
 for(let i=0;i<input.linguistic.length;i++)if(!changed.has(scopeKey(input.linguistic[i].scope)))assert.deepEqual(input.linguistic[i],result.linguistic[i]);
 const {decisions,added}=attachAssociationRequests(result.linguistic,input.plans);
 assert.ok(added>0);
 assert.ok(decisions.filter(r=>r.linguisticStatus===STATUS.admissible).every(r=>r.association?.request&&r.association.A[0]===0&&r.association.A[1]===100));
 const manifest=json('./pending-reviews.json');
 assert.throws(()=>extendPending(input,[{...manifest.reviews[0],gloss:'different reading'}]));
});
test('all integer directness pairs and five F intervals respect normative A/P',()=>assert.equal(arithmeticAudit().checked,51005));
