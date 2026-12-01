import assert from 'node:assert/strict';
import {scopeKey,STATUS} from '../semantic-stage-4.6/engine.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
const documentary=new Set(['reviewed_documentary_summary','verified_documentary_record']);
const transmission=new Set(['borrowing','inheritance','attested_ancestry','morphological_alternation']);
// A source-reviewed formation claim is input evidence, never a lexical classifier
// exception. All inputs are scoped to exact reading IDs and locked documentary facts.
// An attested ancestry step need not fabricate a specific historical donor.
export function hydrateReviewedFormations({inputs,claims,supplement,components,bindings}){
 const added=[],byPlan=new Map(inputs.plans.map(p=>[p.elementId,p]));
 const bound=new Set(bindings.map(b=>b.scope));
 supplement.continuations??=[];
 const refs=new Map();
 for(const row of inputs.linguistic)for(const id of new Set([row.correspondence?.id,...(row.correspondence?.decisions??[]).map(d=>d.id)].filter(Boolean))){
  const bucket=refs.get(id)??[];bucket.push(row);refs.set(id,bucket);
 }
 for(const claim of claims){
  const hits=refs.get(claim.reference)??[];assert.equal(hits.length,1,'review reference must resolve one reading');
  const row=hits[0],q=row.scope,p=byPlan.get(q.elementId),scope=scopeKey(q);
  assert.ok(p&&p.familyId===q.familyId&&p.form===claim.element&&p.kind==='root');
  assert.equal(row.linguisticStatus,STATUS.admissible);
  assert.equal(row.correspondence.status,'confirmed');assert.equal(row.identity.gloss,claim.gloss);
  for(const k of ['language','lemma','nationalForm'])assert.equal(q[k],claim[k]);
  assert.ok(!bound.has(scope),'existing exact binding must not be overwritten');
  const sources=[...new Map(row.sources.filter(s=>s.scope===scope&&documentary.has(s.authority)).map(s=>[s.id,s])).values()];
  assert.ok(sources.some(s=>s.factSHA256===claim.factSHA256),'reviewed source fact changed');
  assert.ok(sources.length&&sources.every(s=>digest(s.fact)===s.factSHA256));
  const component=claim.component;assert.equal(component.language,q.language);assert.ok(component.function&&component.form&&['prefix','suffix','component','verbalization'].includes(component.role));
  const old=components.find(c=>c.id===component.id);
  if(old)assert.deepEqual(old,component);else components.push(component);
  const id='m54:formation:'+digest([scope,component.id]),branch=id+':branch',target=id+':target';
  supplement.nodes.push({id:target,language:q.language,form:q.lemma,kind:'lexeme',branch,lexemeId:q.lexemeId,senseIds:[q.senseId]});
  const evidence=sources.map(s=>{
   const raw={sourceId:s.id,fact:s.fact,factSHA256:s.factSHA256,rawSHA256:s.rawSHA256??null,sourceScope:s.scope,sourceArchiveKind:s.sourceArchiveKind??null,url:s.url,authority:s.authority,formationClaim:claim.rationale};
   return {id:id+':'+s.id,source:s.source,version:s.revision,locator:s.locator,authority:'documentary',raw,sha256:digest(raw)};
  });
  for(const [j,s] of (claim.extra??[]).entries()){
   const raw={url:s.url,note:s.note,sourceType:'consulted dictionary summary; not raw source bytes'};
   evidence.push({id:id+':extra:'+j,source:s.source,version:s.version,locator:s.locator,authority:'documentary',raw,sha256:digest(raw)});
  }
  supplement.evidence.push(...evidence);const ev=evidence.map(e=>e.id),routes=[];
  assert.ok(claim.routes.length&&claim.rationale);
  for(const [j,route] of claim.routes.entries()){
   assert.ok(route.steps.length&&route.steps[0].first===true&&route.steps.filter(s=>s.first).length===1);
   const anchor=id+':'+j+':base';
   supplement.nodes.push({id:anchor,language:route.base[0],form:route.base[1],kind:'lexeme',branch});
   let from=anchor;
   for(const [k,step] of route.steps.entries()){
    const last=k===route.steps.length-1,to=last?target:id+':'+j+':node:'+k;
    if(last){assert.equal(step.language,q.language);assert.equal(step.form,q.lemma)}
    else supplement.nodes.push({id:to,language:step.language,form:step.form,kind:'lexeme',branch});
    const forming=['derivation','composition'].includes(step.type);
    assert.ok(forming||transmission.has(step.type));
    assert.ok(k===0?forming:!forming||step.secondary===true);
    if(k===0){
     if(component.role==='prefix')assert.ok(step.type==='composition'||step.formation==='prefixal');
     else if(component.role==='component')assert.equal(step.type,'composition');
     else assert.equal(step.type,'derivation');
    }
    const edge={id:id+':'+j+':edge:'+k,from,to,type:step.type,status:'proven',direction:'base_to_result',evidence:ev,
      ...(step.type==='derivation'?{formation:step.formation}:{}),
      ...(step.type==='composition'?{componentRole:'documented_meaning_bearing_component'}:{}),
      review:{reviewer:'stage5.4 exact documentary formation review',rationale:claim.rationale}};
    supplement.edges.push(edge);
    if(forming)supplement.marks.push({edge:edge.id,element:claim.element,language:q.language,
      component:k===0?component.id:null,evidence:ev,rationale:claim.rationale,
      ...(k===0&&component.role==='prefix'?{independentPrefix:true}:{}),...(k>0?{transparent:true}:{})});
    if(step.type==='attested_ancestry')supplement.continuations.push({edge:edge.id,element:claim.element,language:q.language,preservesFormation:true,noAdditionalIndependentPrefix:true,
      evidence:ev,rationale:claim.rationale});
    from=to;
   }
   routes.push({anchor,target});
  }
  const binding={scope,reference:claim.reference,element:claim.element,elementId:q.elementId,familyId:q.familyId,kind:p.kind,language:q.language,lemma:q.lemma,nationalForm:q.nationalForm,routes};
  bindings.push(binding);bound.add(scope);added.push({scope,reference:claim.reference,component:component.id,evidence:ev,sourceHashes:sources.map(s=>s.factSHA256),routes});
 }
 return added;
}
