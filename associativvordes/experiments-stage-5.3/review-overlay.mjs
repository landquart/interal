import assert from 'node:assert/strict';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {compileScopedGraph} from './scoped-graph.mjs';
export function extendReviews(document, reviews){
 const doc=structuredClone(document);
 if(doc.schema!=='stage46-native-semantic-graph/1')return doc;
 for(const r of reviews){
  const anchors=doc.sources.filter(s=>s.id===r.anchor);
  assert.equal(anchors.length,1,'review must resolve one original record');
  const a=anchors[0], loc=JSON.parse(a.locator);
  assert.equal(a.rawSHA256,r.rawSHA256);assert.equal(loc.rawSHA256,r.rawSHA256);
  assert.equal(loc.line,r.line);assert.equal(loc.senseSlot,r.senseSlot);
  const ts=doc.nodes.filter(n=>n.scope===a.scope&&n.kind==='target');
  const ns=doc.nodes.filter(n=>n.scope===a.scope&&n.kind==='national_sense');
  assert.equal(ts.length,1);assert.equal(ns.length,1);
  const [t]=ts,[n]=ns;
  assert.equal(t.gloss,r.targetGloss);assert.equal(n.gloss,r.nationalGloss);assert.equal(n.language,r.language);
  assert.ok(!doc.edges.some(e=>e.scope===a.scope&&e.status==='proven'),'supplement only unresolved semantics');
  const id='stage53:'+r.id, source=id+':source', h=id+':intermediate';
  assert.ok(!doc.sources.some(s=>s.id===source));
  const evidence={...r.source,id:source,scope:a.scope,factSHA256:digest(r.source.fact),authority:'reviewed_documentary_summary'};
  doc.sources.push(evidence);
  const edge=(from,to,s,i,status)=>({id:id+':'+i,scope:a.scope,from,to,type:s.type,status,direction:status==='proven'?'base_to_result':'unknown',explanation:s.explanation,evidence:[source,a.id],review:{method:'documentary_reading_review',reviewer:'stage5.3 open documentary review',rationale:s.explanation}});
  if(r.proposed){assert.ok(!r.steps&&!r.intermediate);doc.edges.push(edge(t.id,n.id,r.proposed,0,'proposed'));continue;}
  assert.equal(r.steps.length,2);assert.ok(r.intermediate?.gloss);
  doc.nodes.push({...r.intermediate,id:h,scope:a.scope,kind:'historical_sense'});
  doc.edges.push(edge(t.id,h,r.steps[0],0,'proven'),edge(h,n.id,r.steps[1],1,'proven'));
 }
 return doc;
}
export const reviewCompiler=reviews=>document=>compileScopedGraph(extendReviews(document,reviews));
