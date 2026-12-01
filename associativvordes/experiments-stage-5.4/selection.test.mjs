import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makeRowLookup,findRows} from '../frequency-stage-4.7/sources.mjs';
import {scoreSources} from '../frequency-stage-4.7/scoring.mjs';
import {fixture,runSelection,selectionControls} from '../model-stage-4.8/selection-controls.mjs';
import {STATUS,scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {reviewCompiler} from '../experiments-stage-5.3/review-overlay.mjs';
import {extendPending} from '../experiments-stage-5.3/completion.mjs';
import {evaluateControls} from '../model-stage-4.8/experiment.mjs';
import {modelClassifier} from './classifier.mjs';
import {possibleTop,rankBounded,protectOpenFrontier} from './selection.mjs';
import {makeSourceCache} from './source-cache.mjs';
const json=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
test('indexed retrieval exactly preserves case, accents, order, duplicate rows and variants',()=>{
 const rows=['résumé','resume','RÉSUMÉ','re\u0301sume\u0301','Straße','Strasse','Sohn','son','SON','пан','Пан','ёлка','елка','café','cafe','Regolatore','regolatore','regolatore'].map((spelling,i)=>({rank:String(i+1),spelling,ipm:i}));
 const stats={},lookup=makeRowLookup(rows,{mode:'indexed',stats});
 for(const forms of [[],['résumé'],['resume','RÉSUMÉ'],['Straße'],['Strasse'],['Sohn','SON'],['пан'],['ёлка','елка'],['café'],['regolatore','Regolatore'],['absent']])assert.deepEqual(lookup(forms),findRows(rows,forms));
 assert.ok(stats.comparisons<stats.queries*rows.length);
});
test('source cache only reuses verified requested folded coverage in same locked revision',async()=>{
 const rows=[{rank:'1',spelling:'résumé',ipm:2},{rank:'2',spelling:'Resume',ipm:1},{rank:'3',spelling:'son',ipm:3}];
 let reads=0;const loader=async(s,forms)=>{reads++;return {receipt:{sourceId:s.id,sha256:s.sha256,availability:'verified'},rows:findRows(rows,forms).map(({match,...r})=>r)}};
 const c=makeSourceCache({loader}),s={id:'fixture',sha256:'a'.repeat(64),bytes:10};
 const a=await c.load(s,['résumé']);assert.equal(a.rows.length,2);
 assert.deepEqual(await c.load(s,['RESUME']),a);assert.equal(reads,1);
 await c.load(s,['son']);assert.equal(reads,2);
 assert.deepEqual(await c.load(s,['résumé']),a);assert.equal(reads,2);
 await c.load({...s,sha256:'b'.repeat(64)},['résumé']);assert.equal(reads,3);
});
test('invalid category, repeated source IDs and invalid intervals fail closed',()=>{
 const s=[{id:'one',language:'en',category:'normative'}],o=[{sourceId:'one',ipm:[1,2]}];
 assert.throws(()=>scoreSources([...s,...s],o));assert.throws(()=>scoreSources([{...s[0],category:'unapproved'}],o));
 for(const ipm of [[1],[-1,2],[4,2],[1,2,3],[1,NaN]])assert.throws(()=>scoreSources(s,[{sourceId:'one',ipm}]));
});
test('new exact reviewed models preserve all 60 controls and do not transfer a homonym',async()=>{
 const native=await collectInputs({graphCompiler:reviewCompiler(json('../experiments-stage-5.3/source-reviews.json').reviews)});
 const inputs={...native,linguistic:extendPending(native).linguistic};
 const a=modelClassifier(inputs,{extend:true}),b=modelClassifier(inputs,{extend:true,optimized:true});
 assert.equal(a.added.length,2);
 const result=evaluateControls(json('../model-stage-4.8/controls.json'),b.classifier);
 assert.ok(result.cases.every(r=>r.reference===r.models.hybrid));
 for(const x of b.bindings){assert.deepEqual(a.classifier.classify(x),b.classifier.classify(x))}
 const added=b.bindings.filter(x=>b.added.includes(x.scope));
 const fr=added.find(x=>x.language==='fr'),it=added.find(x=>x.language==='it');
 assert.equal(b.classifier.classify(fr).component.id,'fr-reg-ment');
 assert.equal(b.classifier.classify(it).component.id,'it-reg-tore');
 const row=inputs.linguistic.find(r=>scopeKey(r.scope)===fr.scope);
 assert.equal(b.classifier.bindExactScope({scope:{...row.scope,senseId:'fixture:unrelated'}}),null);
});
test('unresolved high-F competitor cannot certify observed representative or top sample',()=>{
 const a=fixture('observed','same',[20,20],100),b=fixture('competitor','same',[50,50],10);
 const pending={...b,workingMembership:false,lexicalHead:null,frequency:{...b.frequency,status:'unknown'}};
 const original=runSelection([a,pending]),fixed=protectOpenFrontier(original,[a,pending],{inventoryComplete:true});
 assert.equal(original.models[0].representative,scopeKey(a.scope));
 assert.equal(fixed.models[0].representative,null);assert.equal(fixed.models[0].observedRepresentative,scopeKey(a.scope));
 assert.ok(fixed.models[0].openCompetitors.includes(scopeKey(pending.scope)));
 assert.equal(fixed.samples[0].selection.length,0);assert.equal(fixed.samples[0].status,'undetermined');
 assert.equal(fixed.preservedWorking.length,1);assert.equal(fixed.models[0].readings.length,2);
});
test('open source inventory never produces a final sample, even with no known competitor',()=>{
 const rows=[fixture('observed','same',[20,20],100)],r=runSelection(rows);
 const open=protectOpenFrontier(r,rows,{inventoryComplete:false});
 assert.equal(open.samples[0].observedSelection.length,1);assert.equal(open.samples[0].selection.length,0);
 assert.equal(open.models[0].representative,null);assert.equal(open.preservedWorking.length,1);
 const closed=protectOpenFrontier(r,rows,{inventoryComplete:true});
 assert.equal(closed.samples[0].selection.length,1);assert.equal(closed.samples[0].finalSelectionCertified,true);
});
const member=(id,f,a)=>({scope:{familyId:'fixture',elementId:'fixture',language:'en',lexemeId:id,senseId:id+':sense',lemma:id,nationalForm:'fixture'},frequency:{interval:f},association:{A:a}});
test('F screening precedes lazy P and replacement; strict inequality, never equal or open',()=>{
 const models=Array.from({length:5},(_,i)=>({id:'high'+i,members:[member('high'+i,[80,80],[100,100])]}));
 models.push({id:'replace',members:[member('old',[70,70],[100,100]),member('new',[90,90],[0,0])]});
 for(let i=0;i<80;i++)models.push({id:'low'+i,members:[member('low'+i,[1,5],[0,100])]});
 const full=rankBounded(models,{mode:'exhaustive'}),fast=rankBounded(models,{completeInventory:true});
 assert.deepEqual(full.possible,fast.possible);assert.equal(fast.stopped,true);assert.ok(fast.skipped.length>0);
 assert.ok(fast.stopProof.remaining_upper_F.every(x=>x<Math.min(...fast.stopProof.retained_lower_P)));
 assert.ok(!full.possible.includes('replace'));assert.deepEqual(full.evaluated.find(r=>r.id==='replace').representatives,[scopeKey(models[5].members[1].scope)]);
 assert.equal(rankBounded(models,{completeInventory:false}).stopped,false);
 const ties=Array.from({length:6},(_,i)=>({id:String(i),members:[member(String(i),[80,80],[100,100])]}));
 const equal=rankBounded(ties,{completeInventory:true});assert.equal(equal.stopped,false);assert.equal(equal.possible.length,6);
});
test('indexed interval dominance exactly agrees with exhaustive on generated interval pools',()=>{
 let seed=5481;const next=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};
 const interval=()=>{const a=next(101),b=next(101);return [Math.min(a,b),Math.max(a,b)]};
 for(let i=0;i<400;i++){
  const models=Array.from({length:1+next(80)},(_,j)=>({id:'m'+j,members:Array.from({length:1+next(5)},(_,k)=>member(i+':'+j+':'+k,interval(),interval()))}));
  for(const affix of [false,true]){
   const full=rankBounded(models,{mode:'exhaustive',affix});
   const fast=rankBounded(models,{completeInventory:true,affix});
   assert.deepEqual(fast.possible,full.possible);
   const rows=full.evaluated;
   assert.deepEqual(possibleTop(rows,5,'indexed'),possibleTop(rows,5,'exhaustive'));
   if(fast.stopped)assert.ok(fast.stopProof.remaining_upper_F.every(x=>x<Math.min(...fast.stopProof.retained_lower_P)));
  }
 }
});
test('affix and root closed controls preserve full catalog, no duplicate sample model',()=>{
 for(const {registry,rows} of selectionControls()){
  const out=protectOpenFrontier(registry,rows,{inventoryComplete:true});
  assert.deepEqual(out.preservedWorking,registry.preservedWorking);
  assert.deepEqual(out.samples[0].selection,registry.samples[0].selection);
  assert.equal(new Set(out.samples[0].selection.map(x=>x.modelId)).size,5);
 }
});
