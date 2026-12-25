// Word-time only. No index input contains A, Pe, or model judgements.
export const PE_VERSION='2026-10-21-directness-evidence-v1';
const score=x=>Number.isFinite(x)&&x>=0&&x<=100;
const coords=r=>r&&[r.Di,r.Pr,r.Sh].every(x=>Number.isInteger(x)&&score(x))&&typeof r.model==='string'&&r.model.trim()&&typeof r.source==='string'&&r.source.trim();
export function calculateWordPe(frequency,primary,review,independent){
 if(!coords(primary))throw Error('Missing/invalid primary Di, Pr, Sh, model or source');
 const f=frequency?.frequency_score,lo=frequency?.frequency_interval?.min,hi=frequency?.frequency_interval?.max;
 if((f!==null&&!score(f))||!score(lo)||!score(hi)||lo>hi||(f!==null&&(f<lo-1e-9||f>hi+1e-9)))throw Error('Invalid frequency evidence');
 const valid=Boolean(coords(review)&&independent===true&&primary.source!==review.source&&primary.model!==review.model&&/qwen/i.test(primary.model)&&/deepseek/i.test(review.model));
 const a=primary.Di,amin=valid?Math.min(a,review.Di):0,amax=valid?Math.max(a,review.Di):100;
 return {version:PE_VERSION,method:'Pe=F*A/100',A:a,nominal:f===null?null:f*a/100,lower:lo*amin/100,upper:hi*amax/100,verified:valid};
}
export function bindWordEvidence(ctx,r){
 if(!r||r.schema!=='interal/word-directness-evidence/v1'||r.version!==PE_VERSION||ctx?.status!=='matched'||r.family!==ctx.family||r.target!==ctx.target||!r.evidence?.trim?.())return false;
 return ctx.cells[r.language]?.r.some(([id,w,s,m])=>id===r.membership&&w===r.word&&s===r.sense&&m===r.model);
}

export const formatWordPe=x=>new Intl.NumberFormat('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}).format(x);
// New calculations only. Legacy review requests may contain the primary reply;
// their agreement never qualifies as an independent control under this method.
export function directnessFromLiveRequest(frequency,primary){
 try{return calculateWordPe(frequency,{Di:primary?.directness,Pr:primary?.field_relatedness,Sh:primary?.domain_shift,model:primary?.model,source:'current-primary-request'},null,false)}catch{return null}
}
