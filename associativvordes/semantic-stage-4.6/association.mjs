import assert from "node:assert/strict";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {scopeKey} from "./engine.mjs";
export const VERSION="2026-10-21-directness-evidence-v1";
const score=x=>Number.isInteger(x)&&x>=0&&x<=100;
const str=x=>typeof x==="string"&&x.trim().length>0;
export function associationRequest(q,{form,targetMeaning,gloss,swow}){
 assert.ok(str(form)&&str(targetMeaning)&&str(gloss)&&swow&&["available","no_pair","unavailable","observed_zero"].includes(swow.status));
 return {version:VERSION,scope:scopeKey(q),form,lemma:q.lemma,language:q.language,targetMeaning,gloss,swow};
}
function validResponse(x,request,role){
 if(!x||x.requestSHA256!==digest(request)||x.role!==role||!str(x.model)||!str(x.revision)||!x.parameters||typeof x.parameters!=="object"||!str(x.prompt)||!str(x.rawResponse))return null;
 if(role==="primary"&&!/qwen/i.test(x.model)||role==="reviewer"&&!/deepseek/i.test(x.model))return null;
 let v;try{v=JSON.parse(x.rawResponse)}catch{return null}
 if(!["Di","Pr","Sh"].every(k=>score(v[k]))||!str(v.rationale))return null;
 return {...x,scores:{Di:v.Di,Pr:v.Pr,Sh:v.Sh,rationale:v.rationale}};
}
export function associationScore(request,{primary,reviewer,frequency=null}={}){
 const a=validResponse(primary,request,"primary"),b=validResponse(reviewer,request,"reviewer");
 const independent=!!a&&!!b&&b.primaryResponseProvided===false&&a.prompt===b.prompt;
 const nominalA=a?.scores.Di??null,A=independent?[Math.min(a.scores.Di,b.scores.Di),Math.max(a.scores.Di,b.scores.Di)]:[0,100];
 const validF=frequency&&Array.isArray(frequency.interval)&&frequency.interval.length===2&&frequency.interval.every(x=>typeof x==="number"&&Number.isFinite(x)&&x>=0&&x<=100)&&frequency.interval[0]<=frequency.interval[1];
 const F=validF?frequency.interval:[0,100],nominalF=validF&&typeof frequency.nominal==="number"&&Number.isFinite(frequency.nominal)&&frequency.nominal>=F[0]&&frequency.nominal<=F[1]?frequency.nominal:null;
 return {methodologyVersion:VERSION,request,nominalA,A,nominalP:nominalA===null||nominalF===null?null:nominalA*nominalF/100,P:[F[0]*A[0]/100,F[1]*A[1]/100],frequencyStatus:validF?"supplied":"unknown",primary:a,reviewer:b,rawPrimary:primary??null,rawReviewer:reviewer??null,swowBonus:0,reviewComplete:independent,automaticCalculationAcceptance:independent&&validF,empiricallyCalibrated:false,affectsMembership:false,status:independent?"reviewed_model_interval":a?"preliminary_review_missing":"evaluation_unavailable_or_invalid"};
}
