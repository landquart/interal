// Retrieval-only optimizations. No changes to the normative matcher or identity.
import assert from 'node:assert/strict';
import {blocks,compileMatcher} from '../discovery-stage-4.5/engine.mjs';
import {approximateLimit,letters} from '../national-correspondence-stage-4.4/search.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';

export function batchSearch(states,words,{indexed=true}={}){
 const byLang=new Map(),output=new Map();
 for(const state of states){
  const {id,language,form,mode}=state;
  assert.ok(!output.has(id));output.set(id,[]);
  const list=byLang.get(language)??[];list.push({...state,match:compileMatcher(form,language,mode)});byLang.set(language,list);
 }
 let checks=0,wordsSeen=0;
 for(const [language,list] of byLang){
  const active=list.filter(s=>s.mode!=='approximate'||approximateLimit(letters(s.form).length)!==null);
  const indexes=new Map();
  for(const s of active)for(const block of new Set(blocks(s.form,language,s.mode))){
   const n=Array.from(block).length;
   if(!indexes.has(n))indexes.set(n,new Map());
   const m=indexes.get(n),v=m.get(block)??new Set();v.add(s);m.set(block,v);
  }
  for(const word of words.get(language)??[]){
   wordsSeen++;
   let possible=active;
   if(indexed){
    // Identical lowercasing and grapheme normalization to the reference
    // matcher. The blocks are only a necessary condition, never a proof.
    const normalized=Array.from(letters(word).map(c=>c.toLocaleLowerCase(language)).join(''));
    const hits=new Set();
    for(const [length,map] of indexes){
     for(let i=0;i+length<=normalized.length;i++){
      const values=map.get(normalized.slice(i,i+length).join(''));
      if(values)for(const state of values)hits.add(state);
     }
    }
    possible=hits;
   }
   for(const s of possible){
    checks++;const hits=s.match(word);
    if(hits.length)output.get(s.id).push({word,hits});
   }
  }
 }
 return {results:Object.fromEntries(output),checks,wordsSeen};
}

// Same directed proof graph, with reverse reachability pruning. No depth cap,
// no relaxation of the branch or evidence rules. Keep all simple paths.
export function prunedPaths(graph){
 const active=new Map(),reverse=new Map(),ids=new Set(graph.snapshot().nodes.map(n=>n.id));
 for(const e of graph.relations())if(e.pathEligible){
  const list=active.get(e.from)??[];list.push(e);active.set(e.from,list);
  const back=reverse.get(e.to)??[];back.push(e.from);reverse.set(e.to,back);
 }
 const cache=new Map();
 function reachable(to){
  if(cache.has(to))return cache.get(to);
  const seen=new Set([to]),queue=[to];
  for(let i=0;i<queue.length;i++)for(const p of reverse.get(queue[i])??[])if(!seen.has(p)){seen.add(p);queue.push(p)}
  cache.set(to,seen);return seen;
 }
 return ({from,to,maxStates=Infinity})=>{
  assert.ok(ids.has(from)&&ids.has(to)&&from!==to);
  if(maxStates!==Infinity)return graph.paths({from,to,maxStates});
  const canReach=reachable(to),stack=canReach.has(from)?[{node:from,visited:new Set([from]),edges:[]}]:[],paths=[];
  let explored=0;
  while(stack.length){
   const state=stack.pop();explored++;
   if(state.node===to){
    const steps=state.edges;
    paths.push({steps:steps.map(e=>e.id),evidence:[...new Set(steps.flatMap(e=>e.evidence))].sort(),
      derivations:steps.filter(e=>['derivation','composition'].includes(e.type)).map(e=>({id:e.id,formation:e.formation??null}))});
    continue;
   }
   for(const edge of [...(active.get(state.node)??[])].reverse()){
    if(!canReach.has(edge.to)||state.visited.has(edge.to))continue;
    stack.push({node:edge.to,visited:new Set([...state.visited,edge.to]),edges:[...state.edges,edge]});
   }
  }
  paths.sort((a,b)=>stable(a.steps)<stable(b.steps)?-1:stable(a.steps)>stable(b.steps)?1:0);
  return {from,to,status:paths.length?'proven_path':'unresolved',exhaustive:true,explored,paths,
    establishesCorrespondence:false,establishesMembership:false};
 };
}
