import {reviewed,markWitness} from './review.js';
const norm=s=>String(s??'').normalize('NFC').trim().toLowerCase();
const rootKey=s=>norm(s).replace(/-$/,'');
const blocked=new Set(['primary_complete','no_associative_support','conflict']);
export function allowed(ctx,language){return !blocked.has(ctx?.cells?.[language]?.status)}
export function hybridOutcome(ctx, scored=[]){
 if(!ctx||ctx.status!=='matched')return 'not_evaluated';
 const states=Object.values(ctx.cells).map(c=>c.status);if(states.includes('conflict'))return 'conflict';
 if(states.filter(s=>s==='primary_complete').length<4)return states.every(s=>['primary_complete','associative','no_associative_support','search_support'].includes(s))?'not_met':'unresolved';
 const confirmed=scored.some(r=>qualifiedPe(ctx,r)&&r.lower>=35);
 if(confirmed)return 'met';
 return states.every(s=>s==='primary_complete'||s==='no_associative_support')?'not_met':'requires_associative_derivative_and_verified_weight';
}
export function createRegistry(read=async p=>{const r=await fetch(new URL('./data/'+p+'.json',import.meta.url));if(!r.ok)throw Error('registry '+r.status);return r.json()}){
 const cache=new Map();function get(k){if(!cache.has(k))cache.set(k,Promise.resolve().then(()=>read(k)).catch(e=>{cache.delete(k);throw e}));return cache.get(k)}
 return {
 async context(root,meaning,elementType){if(elementType!=='root')return {status:'preposition_not_applicable',cells:{}};const m=await get('manifest');const targets=m.families.filter(([,f,t])=>rootKey(f)===rootKey(root)&&t&&norm(t)===norm(meaning));if(targets.length!==1)return {status:'no_exact_target',cells:{}};
 const [family,form,target]=targets[0],cells=Object.fromEntries(await Promise.all(m.languages.map(async l=>[l,reviewed(await get(l),family)])));return {status:'matched',family,form,target,cells};},
 async decorate(l,entries){const pairs=await get(l+'.weak');return entries.map(e=>{if(!e.family_id)return e;let x=markWitness(pairs,e.family_id,e);return x===e?e:{...x,warnings:[...(x.warnings||[]),'weak_for_documented_inflection']}})}
 };
}
const statusText={primary_complete:'полная первичная представленность — не использовать цепочку',unresolved:'недостаточно данных',element_unreviewed:'тип ещё не проверен',associative:'подтверждённая ассоциативная цепочка',no_associative_support:'установлено отсутствие опоры',search_support:'требуется подтверждение опоры',conflict:'конфликт свидетельств'};
export function renderRegistry(el,ctx,scored=[]){
 if(!el)return;el.replaceChildren();const text=(tag,s)=>{let e=document.createElement(tag);e.textContent=s;return e};
 if(ctx?.status!=='matched'){el.append(text('p',({preposition_not_applicable:'Предлог: первичные слова не проверяются.',no_exact_target:'Нет точного совпадения корня и целевого значения. Правила цепочки не применены.',unavailable:'Реестр недоступен. Первичность и гибридность не установлены.'})[ctx?.status]||'Введите корень и его нормативное значение.'));return}
 el.append(text('p',ctx.form+' — '+ctx.target+'. Гибридность: '+({met:'критерии выполнены',not_met:'не выполнены',conflict:'конфликт данных',requires_associative_derivative_and_verified_weight:'нужна подтверждённая опора с весом ≥35',unresolved:'не установлена'}[hybridOutcome(ctx,scored)]||'не установлена')));
 for(const [l,c] of Object.entries(ctx.cells)){let d=document.createElement('details');d.append(text('summary',l+' · '+(statusText[c.status]||c.status)+' · моделей/записей: '+c.r.length));for(const pos of ['N','V']){const a=c.app?.find(x=>x[0]===pos);d.append(text('p',pos+': '+(a?(a[1]?'применима':'не применима'):'применимость не установлена')))}
 for(const [,w,pos,result,sense] of c.p)d.append(text('p',w+' ('+pos+', '+sense+'): '+({rejected:'не соответствует',confirmed:'подтверждено',unresolved:'не установлено'}[result])));
 if(c.c.length)d.append(text('p','Исторические кандидаты, не прошедшие проверку первичности: '+c.c.map(x=>x[1]).join(', ')));
 const ul=document.createElement('ul');for(const [id,w,s,m] of c.r)ul.append(text('li',w+' · '+s+' · '+m+' · '+id));d.append(ul);el.append(d)}
}

// In-memory interface for an independently reviewed word calculation. Ordinary legacy final_score is never eligible.
export function qualifiedPe(ctx,r){
 if(!r || ctx?.status!=='matched'||r.schema!=='interal/confirmed-sense-pe/v1'||r.method!=='Pe=F*A/100'||r.family!==ctx.family||r.target!==ctx.target||r.verified!==true||!(typeof r.evidence==='string'&&r.evidence.trim())||!Number.isFinite(r.lower)||!Number.isFinite(r.upper)||r.lower<0||r.lower>r.upper||r.upper>100)return false;
 const c=ctx.cells[r.language];return c?.status==='associative'&&c.r.some(([id,w,s,m])=>id===r.membership&&w===r.word&&s===r.sense&&m===r.model);
}
