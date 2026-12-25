import fs from 'node:fs';import assert from 'node:assert/strict';import {createRegistry,allowed,hybridOutcome} from './calculator.js';
const dir=process.argv[2]||new URL('./data/',import.meta.url).pathname;const read=async k=>JSON.parse(fs.readFileSync(dir+'/'+k+'.json'));const reader=createRegistry(read);const live=await reader.context('regul-','правило','root');assert.equal(live.status,'matched');assert(live.cells.en.r.some(r=>r[1]==='regulation'));assert.equal(hybridOutcome(live),'unresolved');assert(allowed(live,'en'));
assert.equal((await reader.context('regul','другое значение','root')).status,'no_exact_target');assert.equal((await reader.context('regul','правило','preposition')).status,'preposition_not_applicable');
const ctx={status:'matched',family:'f',target:'sense',cells:{}};for(const l of ['en','de','es','fr'])ctx.cells[l]={status:'primary_complete',r:[]};ctx.cells.ru={status:'associative',r:[['actual-sense-id','word','s','m']]};ctx.cells.it={status:'unresolved',r:[]};assert(!allowed(ctx,'de'));assert(allowed(ctx,'it'));assert.notEqual(hybridOutcome(ctx),'met');
for(const [id,v,sem,answer] of [['wrong-id',40,true,false],['actual-sense-id',34.999,true,false],['actual-sense-id',35,false,false],['actual-sense-id',35,true,true]])assert.equal(hybridOutcome(ctx,[{schema:'interal/confirmed-sense-pe/v1',method:'Pe=F*A/100',family:'f',target:'sense',language:'ru',membership:id,word:'word',sense:'s',model:'m',lower:v,upper:v,verified:sem,evidence:'test-only'}])==='met',answer);
console.log('Exact target and POS bypass, structural gate, separate support language, protected score identity and threshold verified.');

assert.notEqual(hybridOutcome(ctx,[{final_score:99}]),'met');
const {calculateWordPe,PE_VERSION,bindWordEvidence,formatWordPe}=await import('./word-pe.js');
const primary={Di:75,Pr:100,Sh:25,model:'Qwen',source:'fixture:primary'},rev={Di:50,Pr:20,Sh:55,model:'DeepSeek',source:'fixture:independent'};
const F=v=>({frequency_score:v,frequency_interval:{min:v,max:v}});
const p=calculateWordPe(F(60),primary,rev,true);assert.deepEqual([p.nominal,p.lower,p.upper,p.verified],[45,30,45,true]);assert.equal(formatWordPe(calculateWordPe(F(40.7),primary,rev,true).nominal),'30,53');
const no=calculateWordPe(F(60),primary,null,false);assert.deepEqual([no.nominal,no.lower,no.upper,no.verified],[45,0,60,false]);
assert.throws(()=>calculateWordPe(F(60),{...primary,Pr:null},rev,true));
assert.equal(calculateWordPe({frequency_score:null,frequency_interval:{min:10,max:80}},primary,rev,true).nominal,null);
assert.equal(bindWordEvidence(ctx,{schema:'interal/word-directness-evidence/v1',version:PE_VERSION,family:'f',target:'sense',language:'ru',membership:'actual-sense-id',word:'word',sense:'s',model:'m',evidence:'test'}),true);
console.log('PDF anchors: 40.70 x 75 / 100 = 30.53; 60 x 75 / 100 = 45, checked range 30–45.');
const {directnessFromLiveRequest}=await import('./word-pe.js');const liveP=directnessFromLiveRequest(F(40.7),{directness:75,field_relatedness:100,domain_shift:25,model:'Qwen'});assert.equal(formatWordPe(liveP.nominal),'30,53');assert.equal(liveP.verified,false);assert.equal(directnessFromLiveRequest(F(60),{final_score:99}),null);
