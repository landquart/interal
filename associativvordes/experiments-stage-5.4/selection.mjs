// Complete F screening precedes lazy P evaluation. No pruning of the family catalog.
import assert from 'node:assert/strict';
import {scopeKey,STATUS} from '../semantic-stage-4.6/engine.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
export const valid=x=>Array.isArray(x)&&x.length===2&&x.every(v=>Number.isFinite(v)&&v>=0&&v<=100)&&x[0]<=x[1];
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const F=r=>valid(r.frequency?.interval)?r.frequency.interval:[0,100];
const A=r=>valid(r.association?.A)?r.association.A:[0,100];
const score=(r,affix)=>affix?F(r):[F(r)[0]*A(r)[0]/100,F(r)[1]*A(r)[1]/100];
const hull=xs=>[xs.reduce((a,x)=>Math.min(a,x[0]),100),xs.reduce((a,x)=>Math.max(a,x[1]),0)];
const key=r=>scopeKey(r.scope);
const familyKey=r=>stable([r.scope.familyId,r.scope.language]);
const groupKey=r=>stable([r.familyId,r.language]);
// Equal endpoints remain possible. Strictly better models alone can exclude.
export function possibleTop(rows,k=5,mode='indexed'){
 assert.ok(Number.isInteger(k)&&k>0);
 assert.ok(new Set(rows.map(r=>r.id)).size===rows.length&&rows.every(r=>valid(r.score)));
 if(mode==='exhaustive')return rows.filter(a=>rows.filter(b=>b.score[0]>a.score[1]).length<k).map(r=>r.id);
 assert.equal(mode,'indexed');
 const lower=rows.map(r=>r.score[0]).sort((a,b)=>a-b);
 function upperBound(x){let l=0,h=lower.length;while(l<h){const m=(l+h)>>>1;if(lower[m]<=x)l=m+1;else h=m}return l}
 return rows.filter(r=>lower.length-upperBound(r.score[1])<k).map(r=>r.id);
}
export function rankBounded(models,{limit=5,completeInventory=false,mode='bounded',affix=false}={}){
 // Inputs must include ALL verified working members of each known model. All
 // F-possible representatives, including exact ties, are fixed first.
 assert.ok(Number.isInteger(limit)&&limit>0&&['bounded','exhaustive'].includes(mode));
 assert.ok(new Set(models.map(m=>m.id)).size===models.length);
 const screened=models.filter(m=>m.members.length).map(m=>{
  assert.ok(m.members.every(r=>valid(r.frequency?.interval)));
  const floor=m.members.reduce((v,r)=>Math.max(v,F(r)[0]),0);
  const pool=m.members.filter(r=>F(r)[1]>=floor);
  return {id:m.id,pool,upperF:pool.reduce((a,r)=>Math.max(a,F(r)[1]),0)};
 }).sort((a,b)=>b.upperF-a.upperF||cmp(a.id,b.id));
 const evaluated=[],lower=[];let evaluatedMembers=0,stopped=false,skipped=[],stopProof=null;
 for(let i=0;i<screened.length;i++){
   // Lower bounds of models whose representative set is already screened;
   // equality and missing inventory are never sufficient.
   if(mode==='bounded'&&completeInventory&&lower.length>=limit&&screened[i].upperF<lower[limit-1]){
     stopped=true;skipped=screened.slice(i).map(r=>({id:r.id,upperF:r.upperF}));stopProof={remaining_complete:true,remaining_upper_F:skipped.map(r=>r.upperF),retained_lower_P:lower.slice(0,limit)};break;
   }
   const m=screened[i];evaluatedMembers+=m.pool.length;
   const row={id:m.id,score:hull(m.pool.map(r=>score(r,affix))),representatives:m.pool.map(key).sort()};
   evaluated.push(row);lower.push(row.score[0]);lower.sort((a,b)=>b-a);if(lower.length>limit)lower.pop();
 }
 const possible=possibleTop(evaluated,limit,mode==='exhaustive'?'exhaustive':'indexed').sort();
 return {possible,evaluated,stopped,skipped,stopProof,evaluatedMembers,totalModels:screened.length,totalPossibleRepresentatives:screened.reduce((n,r)=>n+r.pool.length,0)};
}
export function protectOpenFrontier(registry,decisions,{inventoryComplete=false,mode='indexed'}={}){
 assert.ok(['indexed','exhaustive'].includes(mode));
 const byScope=new Map(decisions.map(r=>[key(r),r])),reviews=new Map(registry.reviews.map(r=>[r.scope,r]));
 const assigned=new Map(registry.models.flatMap(m=>m.readings.map(r=>[r.scope,m.id])));
 const groups=new Map();
 for(const r of decisions){
  if(!r.scope.familyId||r.status===STATUS.negative)continue;
  const k=familyKey(r),g=groups.get(k)??[];g.push(r);groups.set(k,g);
 }
 const models=registry.models.map(m=>{
  const known=m.working.map(k=>byScope.get(k)),floor=known.reduce((n,r)=>Math.max(n,F(r)[0]),0);
  const open=(groups.get(groupKey(m))??[]).filter(r=>{
    const k=key(r),a=assigned.get(k);
    if(r.workingMembership&&a||(!r.workingMembership&&r.linguisticStatus===STATUS.admissible&&F(r)[1]===0))return false;
    if(a)return a===m.id&&F(r)[1]>=floor;
    const review=reviews.get(k);
    return F(r)[1]>=floor&&(!review?.candidates?.length||review.candidates.includes(m.component.id)||
       review.alternatives?.some(p=>!p.complete)||review.blockers?.length);
  });
  const choices=known.filter(r=>F(r)[1]>=floor);
  const boundRows=[...choices,...open];
  const affix=m.kind==='affix';
  // A higher-F yet unconfirmed derivative may replace the observed winner
  // with much lower A. Its lower P must not be used to prune other models.
  const possibleScore=boundRows.length?hull(boundRows.map(r=>score(r,affix))):[0,100];
  return {...m,observedRepresentative:m.representative,openCompetitors:open.map(key).sort(),
    representative:inventoryComplete&&!open.length?m.representative:null,
    representativeLexeme:inventoryComplete&&!open.length?m.representativeLexeme:null,
    possibleScore,guaranteedPresent:known.length>0,modelPoolClosed:inventoryComplete&&!open.length};
 });
 const samples=registry.samples.map(s=>{
  const local=models.filter(m=>groupKey(m)===groupKey(s)),g=groups.get(groupKey(s))??[];
  const frontier=g.filter(r=>!assigned.has(key(r))&&F(r)[1]>0);
  const guaranteed=local.filter(m=>m.guaranteedPresent);
  const lowers=guaranteed.map(m=>m.possibleScore[0]).sort((a,b)=>b-a);
  const cutoff=lowers.length>=5?lowers[4]:null;
  const possible=local.filter(m=>m.working.length||m.openCompetitors.length||m.readings.some(r=>F(byScope.get(r.scope))[1]>0))
    .filter(m=>mode==='exhaustive'?guaranteed.filter(n=>n.id!==m.id&&n.possibleScore[0]>m.possibleScore[1]).length<5:cutoff===null||m.possibleScore[1]>=cutoff);
  const relevantFrontier=frontier.filter(r=>cutoff===null||F(r)[1]>=cutoff);
  const relevantCompetitors=possible.flatMap(m=>m.openCompetitors);
  const pending=relevantCompetitors.length>0||relevantFrontier.length>0;
  const complete=inventoryComplete&&!pending;
  const resolved=complete&&s.status==='confirmed'&&s.selection.every(item=>possible.some(m=>m.id===item.modelId&&m.representative===item.scope))&&possible.length===s.selection.length;
  return {...s,observedSelection:s.selection,observedStatus:s.status,observedSupport:s.support,
    selection:resolved?s.selection:[],support:resolved?s.support:null,status:resolved?'confirmed':complete&&s.status==='empty'?'empty':'undetermined',
    orderResolved:resolved&&s.orderResolved,inventoryComplete,finalSelectionCertified:resolved,
    pending:[...new Set([...s.pending,...frontier.map(key),...local.flatMap(m=>m.openCompetitors)])].sort(),
    possibleModelIds:possible.map(m=>m.id).sort(),possibleNewModelScopes:frontier.map(key).sort(),
    calculationRelevantPending:[...new Set([...relevantCompetitors,...relevantFrontier.map(key)])].sort(),cutoffLowerP:cutoff};
 });
 const {fingerprint,history,...rest}=registry;
 const payload={...rest,models,samples,affixes:registry.affixes.map(a=>samples.some(s=>s.familyId===a.familyId&&!s.finalSelectionCertified)?{...a,observedAcceptance:a.acceptance,acceptance:{status:'undetermined'}}:a),
  frontierPolicy:{inventoryComplete,method:'retain unreviewed and frequency/head-pending alternatives; no final sample from an open inventory'}};
 const fp=digest(payload);return {...payload,fingerprint:fp,history:[...history,{previous:fingerprint,fingerprint:fp,changes:[],reason:'calculation completeness guard'}]};
}
