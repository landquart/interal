// Frozen component comparison: label-free, exact validation identifiers only.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compileDevelopment} from '../semantic-stage-4.6/development.mjs';
import {compileScopedGraph} from './scoped-graph.mjs';
import {compileSemanticGraph,STATUS} from '../semantic-stage-4.6/engine.mjs';
const input=JSON.parse(readFileSync(0,'utf8'));assert.equal(input.split,'internal_validation');
const a=compileDevelopment(),b=compileDevelopment({graphCompiler:compileScopedGraph});
const registered=new Set([...a.plan.values()].map(p=>p.familyId));
const ga=compileSemanticGraph(a.doc),gb=compileScopedGraph(b.doc);
const predictions={baseline:[],scoped:[]};
for(const item of input.scopes){
 const q=item.q;assert.ok(!registered.has(q.familyId),'validation family overlaps development graph');
 for(const [name,component,graph] of [['baseline',a,ga],['scoped',b,gb]]){
  const r=component.engine.evaluate(q),s=graph.query(q);
  assert.equal(r.status,STATUS.unknown);assert.equal(r.workingMembership,false);assert.equal(s.status,'unresolved');assert.equal(s.proofEdges.length,0);
  predictions[name].push({family_id:q.familyId,language:q.language,lexeme_id:q.lexemeId,sense_id:q.senseId,status:'unresolved',evidence:[],diagnostics:{reason:'no reviewed source scope in frozen development graph',sourceGraphCovered:false}});
 }
}
console.log(JSON.stringify({predictions,registeredFamilies:registered.size-Number(registered.has(null)),sourceGraphCoverage:0,independentTestUsed:false}));
