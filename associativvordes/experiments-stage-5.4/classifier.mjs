import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compileModelClassifier} from '../model-stage-4.8/classifier.mjs';
import {components,documentaryGraph} from '../model-stage-4.8/documentary.mjs';
import {prunedPaths} from '../experiments-stage-5.2/search.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {scopeKey,STATUS} from '../semantic-stage-4.6/engine.mjs';
import {hydrateReviewedFormations} from './reviewed-formations.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
export function modelClassifier(inputs,{mode='hybrid',optimized=false,extend=false,formationBridge=true}={}){
 const historical=read('../historical-analysis-stage-4.3/reviewed-graph.json');
 const supplement=documentaryGraph(historical),parts=structuredClone(components),bindings=structuredClone(inputs.bindings);
 const evidenceReviews=read('../experiments-stage-5.3/pending-reviews.json').reviews;
 const reviews=read('./model-reviews.json').reviews,added=[];
 if(extend)for(const review of reviews){
  const source=evidenceReviews.find(r=>r.reference===review.reference);
  const hits=inputs.linguistic.filter(r=>r.sourceRows?.some(s=>s.id===review.reference&&s.kind==='original-4.4'));
  assert.ok(source);assert.equal(hits.length,1);const row=hits[0],q=row.scope;
  assert.equal(row.linguisticStatus,STATUS.admissible);
  assert.equal(row.identity.gloss,source.gloss);
  for(const field of ['familyId','elementId','language','lemma','nationalForm'])assert.equal(q[field],source[field]);
  assert.equal(source.history.at(-1).form,review.base);
  assert.equal(source.parts.at(-1)[1],review.terminalSuffix);
  const component=parts.find(p=>p.id===review.component.id);
  if(component)assert.deepEqual(component,review.component);else parts.push(review.component);
  const id='m54:'+digest([scopeKey(q),review.component.id]),anchor=id+':base',target=id+':reading';
  const branch=id+':branch',evidence=source.sources.map(s=>({id:id+':'+s.id,source:s.name,version:s.version,locator:s.locator,
   authority:'documentary',raw:{url:s.url,note:s.summary},sha256:digest({url:s.url,note:s.summary})}));
  const refs=evidence.map(e=>e.id);
  supplement.evidence.push(...evidence);
  supplement.nodes.push({id:anchor,language:q.language,form:review.base,kind:'lexeme',branch},
    {id:target,language:q.language,form:q.lemma,kind:'lexeme',branch,lexemeId:q.lexemeId,senseIds:[q.senseId]});
  const edge={id:id+':formation',from:anchor,to:target,type:'derivation',formation:'suffixal',direction:'base_to_result',status:'proven',
   evidence:refs,review:{reviewer:'stage5.4 documentary model review',rationale:review.rationale}};
  supplement.edges.push(edge);supplement.marks.push({edge:edge.id,element:source.form,language:q.language,
   component:review.component.id,evidence:refs,rationale:review.rationale});
  const binding={scope:scopeKey(q),reference:review.reference,element:source.form,elementId:q.elementId,familyId:q.familyId,kind:'root',
    language:q.language,lemma:q.lemma,nationalForm:q.nationalForm,routes:[{anchor,target}]};
  assert.ok(!bindings.some(b=>b.scope===binding.scope));bindings.push(binding);added.push(binding.scope);
 }
 const bridgeAdded=extend&&formationBridge?hydrateReviewedFormations({inputs,claims:read('./reviewed-formations.json').claims,supplement,components:parts,bindings}):[];
 let stats={calls:0,hits:0,pathCalls:0,pathHits:0};const cache=new Map();
 const pathResolver=optimized?graph=>{
   const run=prunedPaths(graph),memo=new Map();
   return q=>{stats.pathCalls++;const key=stable(q);if(memo.has(key)){stats.pathHits++;return structuredClone(memo.get(key))}
     const answer=run(q);memo.set(key,answer);return structuredClone(answer)};
 }:undefined;
 const base=compileModelClassifier({historical,supplement,marks:supplement.marks,components:parts,pathResolver});
 const classifier={...base,classify(request,approach=mode){
   stats.calls++;if(!optimized)return base.classify(request,approach);
   const k=stable([request,approach]);if(cache.has(k)){stats.hits++;return structuredClone(cache.get(k))}
   const answer=base.classify(request,approach);cache.set(k,answer);return structuredClone(answer);
 }};
 return {classifier,bindings,added,bridgeAdded,stats};
}
