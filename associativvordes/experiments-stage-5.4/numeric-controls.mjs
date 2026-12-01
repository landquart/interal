// Explicit fixtures; never mixed with source observations.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {scoreSources,affixSupport} from '../frequency-stage-4.7/scoring.mjs';
import {rankBounded} from './selection.mjs';
const sourceLock=JSON.parse(readFileSync(new URL('../frequency-stage-4.7/source-lock.json',import.meta.url)));
let seed=54123;const next=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};
const value=()=>[0,0.000001,0.02,1,3,7,100,299,300,301,1000][next(11)];
const interval=()=>{const a=value(),b=value();return next(4)===0?[0,null]:next(3)===0?[a,a]:[Math.min(a,b),Math.max(a,b)]};
const controls=[],affix=[];
for(const language of ['en','de','fr','es','it','ru']){
 const sources=sourceLock.sources.filter(s=>s.language===language);
 for(let i=0;i<150;i++){
  const observations=sources.map(s=>({sourceId:s.id,ipm:interval()}));
  controls.push({language,sources:sources.map(({id,category})=>({id,category})),observations,actual:scoreSources(sources,observations)});
 }
 for(let i=0;i<30;i++){
  const rows=Array.from({length:1+next(5)},(_,j)=>({scope:{familyId:'fixture',language,lexemeId:'fixture:'+j},modelId:'fixture:model:'+j,workingMembership:true,
   frequency:{status:'confirmed',observations:sources.map(s=>({sourceId:s.id,ipm:interval()}))}}));
  affix.push({language,sources:sources.map(({id,category})=>({id,category})),rows,actual:affixSupport(sources,rows)});
 }
}
const ranking=[];
for(let i=0;i<150;i++){
 const member=(id,f,a)=>({scope:{familyId:'fixture',elementId:'fixture',language:'en',nationalForm:'fixture',lemma:id,lexemeId:id,senseId:id+':s'},frequency:{interval:f},association:{A:a}});
 const models=Array.from({length:30+next(30)},(_,j)=>{
  const high=j<6,lo=high?70+next(20):next(40),hi=lo+(high?next(101-lo):next(20)),a=high?[90,100]:[0,100];
  return {id:'m'+j,members:[member('w'+j,[lo,hi],a)]};
 });
 const a=rankBounded(models,{mode:'exhaustive'}),b=rankBounded(models,{completeInventory:true});
 assert.deepEqual(a.possible,b.possible);
 ranking.push({models,full:a,fast:b});
}
writeFileSync(process.argv[2],JSON.stringify({scope:'synthetic numeric and branch-bound controls only',controls,affix,ranking})+'\n');
console.log(JSON.stringify({F:controls.length,affix:affix.length,ranking:ranking.length,stopped:ranking.filter(r=>r.fast.stopped).length,evaluatedFull:ranking.reduce((n,r)=>n+r.full.evaluatedMembers,0),evaluatedFast:ranking.reduce((n,r)=>n+r.fast.evaluatedMembers,0)}));
