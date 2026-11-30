import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createGlemmLocatorIndex} from './glemm-locator-index.mjs';
import {replayEngine} from './correspondence-engine.mjs';
const read=n=>readFileSync(new URL(n,import.meta.url));
const sha=b=>createHash('sha256').update(b).digest('hex');
const receipt=JSON.parse(read('../../audit/associative-index-stage-4.4/glemm-archive-recovery-receipt.json'));
const queries=read('glemm-archive-queries.json');
test('real archive receipt and query projection are pinned; incomplete or altered locators are rejected',()=>{
 assert.equal(sha(queries),receipt.querySHA256);
 assert.equal(receipt.selectedRecords,3606);
 assert.equal(receipt.casesWithCandidates,96);
 assert.throws(()=>createGlemmLocatorIndex(receipt,queries,Buffer.from('{}')));
});
// Synthetic isolated interface fixture. No source result or new lexical evidence.
function fixture(){
 const r=structuredClone(receipt),a=r.artifacts.find(x=>x.language==='en');
 const q=Buffer.from(JSON.stringify([['fixture','en','fixtureword']]));
 const rowSHA='a'.repeat(64),line=2;
 const evidenceId='evidence:'+sha(JSON.stringify([a.artifact,r.sourceRevision,a.sha256,null,line,rowSHA,'isolated-morphology-import/1.0.2']));
 const loc=Buffer.from(JSON.stringify({fixture:[[a.artifact,line,rowSHA,evidenceId]]}));
 for(const x of r.artifacts)x.selected=Number(x.artifact===a.artifact);
 Object.assign(r,{querySHA256:sha(q),fullLocatorFileSHA256:sha(loc),cases:1,casesWithCandidates:1,selectedRecords:1,caseSummaries:[{id:'fixture',language:'en',lemma:'fixtureword',candidateRecords:1,establishesCorrespondence:false,establishesMembership:false}]});
 return {r,q,loc};
}
test('isolated fixture tests exact lookup, unprojected words and source row integrity',()=>{
 const {r,q,loc}=fixture(),idx=createGlemmLocatorIndex(r,q,loc);
 assert.equal(idx.lookup({language:'en',lemma:'fixtureword'}).candidates.length,1);
 assert.equal(idx.lookup({language:'de',lemma:'fixtureword'}).status,'not_projected');
 assert.equal(idx.lookup({language:'en',lemma:'other'}).exhaustiveForProjection,false);
 assert.equal(idx.lookup({language:'en',lemma:'fixtureword'}).exhaustiveForCorrespondence,false);
 const broken=JSON.parse(loc);broken.fixture[0][1]=3;const b=Buffer.from(JSON.stringify(broken));r.fullLocatorFileSHA256=sha(b);
 assert.throws(()=>createGlemmLocatorIndex(r,q,b));
});
test('integrated engine exposes morphological candidates but cannot authorize a reading from them',()=>{
 const {r,q,loc}=fixture(),idx=createGlemmLocatorIndex(r,q,loc),{engine,report}=replayEngine(undefined,idx);
 const g=report.registry.confirmed[0];
 const res=engine.discover({elementId:g.elementId,language:'en',lemma:'fixtureword'});
 assert.equal(res.glemm.candidates.length,1);assert.equal(res.reviewed.length,0);
 assert.equal(res.glemm.candidates[0].establishesCorrespondence,false);
 assert.equal(engine.evaluate({elementId:g.elementId,language:'en',lemma:'fixtureword',lexemeId:'unknown',senseId:'unknown',nationalForm:g.nationalForm}).status,'unsupported');
});
