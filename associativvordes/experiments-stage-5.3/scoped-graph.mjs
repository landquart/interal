import assert from 'node:assert/strict';
import {compileSemanticGraph,scopeKey,LANGS} from '../semantic-stage-4.6/engine.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';

// Validate using the existing documentary contract; indexing does not confer authority.
// The stricter endpoint traversal and route-local conflict policy are experimental.
export function compileScopedGraph(document,{conflicts='route'}={}) {
  assert.ok(['route','scope'].includes(conflicts));
  const baseline=compileSemanticGraph(document), doc=baseline.snapshot();
  const scopes=new Map(), sources=new Map(doc.sources.map(s=>[s.id,s]));
  const group=k=>{if(!scopes.has(k))scopes.set(k,{nodes:[],edges:[],contrasts:[]});return scopes.get(k)};
  for(const n of doc.nodes)group(n.scope).nodes.push(n);
  for(const e of doc.edges)group(e.scope).edges.push(e);
  for(const c of doc.contrasts??[])group(c.scope).contrasts.push(c);
  const cache=new Map();
  const key=e=>JSON.stringify([e.from,e.to,e.type]);
  function adjacency(edges,reverse=false){
    const map=new Map();
    for(const e of edges){const k=reverse?e.to:e.from, list=map.get(k)??[];list.push(e);map.set(k,list)}
    return map;
  }
  function visit(start,map,reverse=false){
    const found=new Set([start]),queue=[start],parent=new Map();
    for(let i=0;i<queue.length;i++)for(const e of map.get(queue[i])??[]){
      const n=reverse?e.from:e.to;if(found.has(n))continue;
      found.add(n);queue.push(n);parent.set(n,e);
    }
    return {found,parent};
  }
  const routeEdges=(edges,t,r)=>{
    const f=visit(t,adjacency(edges)),b=visit(r,adjacency(edges,true),true);
    return {connected:f.found.has(r),parent:f.parent,edges:edges.filter(e=>f.found.has(e.from)&&b.found.has(e.to))};
  };
  const receipts=rows=>[...new Set(rows.flatMap(e=>e.evidence))].sort().map(id=>sources.get(id));
  function query(q){
    assert.ok(q&&LANGS.includes(q.language)&&['elementId','lexemeId','senseId','nationalForm','lemma'].every(k=>typeof q[k]==='string'&&q[k].trim())&&
      (typeof q.familyId==='string'&&q.familyId.trim()||q.familyId===null&&typeof q.unregisteredScopeId==='string'&&q.unregisteredScopeId.trim()));
    const scope=scopeKey(q);if(cache.has(scope))return structuredClone(cache.get(scope));
    const local=scopes.get(scope)??{nodes:[],edges:[],contrasts:[]};
    const targets=local.nodes.filter(n=>n.kind==='target');
    const readings=local.nodes.filter(n=>n.kind==='national_sense'&&n.language===q.language&&n.lexemeId===q.lexemeId&&n.senseId===q.senseId);
    const contradictory=local.edges.filter(e=>e.status==='contradictory');
    const blocked=new Set(contradictory.map(key));
    const active=local.edges.filter(e=>e.status==='proven'&&!blocked.has(key(e)));
    const alternatives=local.edges.filter(e=>e.status!=='proven'||blocked.has(key(e)));
    let out={status:'unresolved',scope,paths:[],proofEdges:[],nodes:[],evidence:[],alternatives,contrasts:[],exhaustive:true,establishesMembership:false};
    const diagnostics={targetCount:targets.length,exactReadingCount:readings.length,excludedEndpointEdges:[],relevantConflicts:[],allConflicts:contradictory.map(e=>e.id),alternativeEvidence:receipts([...alternatives,...local.contrasts])};
    if(targets.length===1&&readings.length===1){
      const t=targets[0],r=readings[0];
      // A different national reading is not a historical intermediate node.
      // No path can exit the queried national reading or re-enter the target.
      const permitted=new Set([t.id,r.id,...local.nodes.filter(n=>n.kind==='historical_sense').map(n=>n.id)]);
      const allowed=e=>permitted.has(e.from)&&permitted.has(e.to)&&e.from!==r.id&&e.to!==t.id;
      const valid=active.filter(allowed),proof=routeEdges(valid,t.id,r.id);
      diagnostics.excludedEndpointEdges=local.edges.filter(e=>!allowed(e)).map(e=>e.id);
      // A contradiction is relevant even if it is the edge that would complete
      // an otherwise blocked route. Proposed/model edges cannot complete it.
      const potential=routeEdges(local.edges.filter(e=>allowed(e)&&['proven','contradictory'].includes(e.status)),t.id,r.id);
      const relevant=potential.edges.filter(e=>e.status==='contradictory');
      diagnostics.relevantConflicts=relevant.map(e=>e.id);
      const negative=local.contrasts.filter(c=>c.target===t.id&&c.sense===r.id&&c.status==='proven');
      const conflict=(proof.connected&&negative.length>0)||relevant.length>0||
        ((conflicts==='scope'||!proof.connected)&&contradictory.length>0);
      const witness=[];
      if(proof.connected)for(let n=r.id;n!==t.id;){const e=proof.parent.get(n);assert.ok(e);witness.unshift(e.id);n=e.from}
      out={...out,status:conflict?'contradictory':proof.connected?'documented_path':negative.length?'documented_contrast':'unresolved',
        paths:proof.connected?[{from:t.id,to:r.id,steps:witness}]:[],proofEdges:proof.edges,nodes:local.nodes,
        evidence:receipts([...proof.edges,...negative]),contrasts:negative};
    }
    out.diagnostics=diagnostics;cache.set(scope,out);return structuredClone(out);
  }
  return {query,fingerprint:baseline.fingerprint,algorithmFingerprint:digest(['stage53-scoped-graph/1',conflicts]),snapshot:baseline.snapshot};
}
