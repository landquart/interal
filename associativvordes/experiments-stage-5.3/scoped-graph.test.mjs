import test from 'node:test';
import assert from 'node:assert/strict';
import {compileSemanticGraph,scopeKey,TYPES} from '../semantic-stage-4.6/engine.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {compileScopedGraph} from './scoped-graph.mjs';
// Synthetic structural controls only. Never used as linguistic evidence.
const q={familyId:'fixture:f',elementId:'fixture:e',language:'en',lexemeId:'l',senseId:'s',nationalForm:'base',lemma:'fixture'};
const scope=scopeKey(q);
const n=(id,kind,extras={})=>({id,scope,kind,language:kind==='target'?'interal':'en',gloss:id,...extras});
const target=n('t','target'),reading=n('r','national_sense',{lexemeId:'l',senseId:'s'});
const source={id:'src',scope,source:'fixture',revision:'1',locator:'fixture',fact:'fixture',factSHA256:digest('fixture'),authority:'reviewed_documentary_summary'};
const e=(id,from,to,status='proven',type='historical_change')=>({id,scope,from,to,status,type,direction:'base_to_result',evidence:['src'],explanation:'fixture',review:{method:'documentary_reading_review',reviewer:'fixture',rationale:'fixture'}});
const d=(edges,nodes=[],contrasts=[])=>({nodes:[target,reading,...nodes],sources:[source],edges,contrasts});
const run=x=>compileScopedGraph(x).query(q);
test('all documented relation types remain valid',()=>{for(const t of TYPES)assert.equal(run(d([e('e','t','r','proven',t)])).status,'documented_path')});
test('other national sense cannot be a bridge',()=>{
 const x=d([e('a','t','other'),e('b','other','r')],[n('other','national_sense',{lexemeId:'l',senseId:'other'})]);
 assert.equal(compileSemanticGraph(x).query(q).status,'documented_path');
 const y=run(x);assert.equal(y.status,'unresolved');assert.deepEqual(y.diagnostics.excludedEndpointEdges,['a','b']);
});
test('irrelevant contradictions stay auditable without blocking exact route',()=>{
 const x=d([e('a','t','r'),e('b','h1','h2','contradictory')],[n('h1','historical_sense'),n('h2','historical_sense')]);
 assert.equal(compileSemanticGraph(x).query(q).status,'contradictory');
 assert.equal(compileScopedGraph(x,{conflicts:'scope'}).query(q).status,'contradictory');
 const y=run(x);assert.equal(y.status,'documented_path');assert.deepEqual(y.diagnostics.allConflicts,['b']);
 assert.equal(y.diagnostics.alternativeEvidence[0].id,'src');
});
test('contradiction on a possible exact path still blocks even with another positive path',()=>{
 const x=d([e('a','t','r'),e('b','t','h'),e('c','h','r','contradictory')],[n('h','historical_sense')]);
 assert.equal(run(x).status,'contradictory');assert.deepEqual(run(x).diagnostics.relevantConflicts,['c']);
});
test('contradiction blocking the only path is never a proof',()=>{
 const x=d([e('a','t','h'),e('b','h','r'),e('c','h','r','contradictory')],[n('h','historical_sense')]);
 assert.equal(run(x).status,'contradictory');assert.equal(run(x).paths.length,0);
});
test('unknown/proposed evidence cannot complete a path',()=>{
 const x=d([e('a','t','h'),e('b','h','r','proposed')],[n('h','historical_sense')]);
 assert.equal(run(x).status,'unresolved');
});
test('long paths, historical cycles and alternatives remain preserved',()=>{
 const nodes=Array.from({length:120},(_,i)=>n('h'+i,'historical_sense'));
 const edges=[e('start','t','h0'),...nodes.slice(1).map((_,i)=>e('e'+i,'h'+i,'h'+(i+1))),e('last','h119','r'),e('cycle','h119','h1'),e('alt','h118','r')];
 const y=run(d(edges,nodes));assert.equal(y.status,'documented_path');assert.equal(y.proofEdges.length,edges.length);assert.ok(y.paths[0].steps.length>100);
});
test('duplicate exact reading cannot be selected by lexical overlap',()=>{
 const x=d([e('a','t','r')],[n('r2','national_sense',{lexemeId:'l',senseId:'s'})]);
 assert.equal(run(x).status,'unresolved');assert.equal(run(x).diagnostics.exactReadingCount,2);
});
test('scope, source hash and authority validated by baseline contract',()=>{
 const x=d([e('a','t','r')]);x.sources[0]={...source,authority:'model_proposal'};assert.throws(()=>compileScopedGraph(x));
 const y=d([e('a','t','r')]);y.sources[0]={...source,fact:'changed'};assert.throws(()=>compileScopedGraph(y));
 const g=compileScopedGraph(d([e('a','t','r')]));assert.equal(g.query({...q,familyId:'other'}).status,'unresolved');
});
test('exact contrast remains negative or conflict; no promotion',()=>{
 const c={id:'c',scope,target:'t',sense:'r',status:'proven',evidence:['src'],explanation:'fixture',review:{method:'documentary_reading_review',reviewer:'fixture',rationale:'fixture'}};
 assert.equal(run(d([],[],[c])).status,'documented_contrast');
 assert.equal(run(d([e('a','t','r')],[],[c])).status,'contradictory');
});
