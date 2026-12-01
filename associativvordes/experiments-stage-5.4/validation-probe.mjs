// Frozen label-free comparison: no reviewed validation evidence or tuning.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {batchSearch} from '../experiments-stage-5.2/search.mjs';
import {approximateLimit,letters} from '../national-correspondence-stage-4.4/search.mjs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {reviewCompiler} from '../experiments-stage-5.3/review-overlay.mjs';
import {extendPending} from '../experiments-stage-5.3/completion.mjs';
import {modelClassifier} from './classifier.mjs';
import {prepareFrequency} from '../frequency-stage-4.7/engine.mjs';
import {readSourceLock} from '../frequency-stage-4.7/sources.mjs';
import {makeSourceCache} from './source-cache.mjs';
import {scopeKey} from '../semantic-stage-4.6/engine.mjs';
const json=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
const input=JSON.parse(readFileSync(0,'utf8'));assert.equal(input.split,'internal_validation');
const base=await collectInputs(),native=await collectInputs({graphCompiler:reviewCompiler(json('../experiments-stage-5.3/source-reviews.json').reviews)});
const enhanced={...native,linguistic:extendPending(native).linguistic};
const selected=modelClassifier(enhanced,{optimized:true,extend:true}).classifier;
const known=new Set(base.plans.map(p=>p.familyId));
const states=[];
for(const q of input.queries){
 assert.ok(!known.has(q.family_id));
 for(const mode of ['exact','approximate']){
  if(mode==='approximate'&&approximateLimit(letters(q.element).length)===null)continue;
  states.push({id:q.id+'/'+mode,query:q.id,language:q.language,form:q.element,mode});
 }
}
const words=new Map(Object.entries(input.words)),start=process.hrtime.bigint();
const a=batchSearch(states,words,{indexed:false}),mid=process.hrtime.bigint(),b=batchSearch(states,words),end=process.hrtime.bigint();
assert.deepEqual(a.results,b.results);
function results(run){
 const byQuery=new Map(input.queries.map(q=>[q.id,new Map()]));
 for(const s of states)for(const h of run.results[s.id]){
  const m=byQuery.get(s.query),row=m.get(h.word)??{word:h.word,channels:[]};
  row.channels.push(s.mode);m.set(h.word,row);
 }
 return [...byQuery].map(([id,m])=>({id,status:'completed',candidates:[...m.values()]}));
}
const scopes=input.scopes.map(item=>{
 const q=item.q;assert.ok(!known.has(q.familyId));assert.equal(base.classifier.bindExactScope({scope:q}),null);assert.equal(selected.bindExactScope({scope:q}),null);
 return {family_id:q.familyId,language:q.language,lexeme_id:q.lexemeId,sense_id:q.senseId,status:'unresolved',evidence:[],diagnostics:{reason:'no reviewed model or membership scope in frozen development graph'}};
});
const lock=await readSourceLock(),cache=makeSourceCache(),sourceLoader=cache.load.bind(cache),queries=input.scopes.map(x=>x.q),scan={},indexed={};
const f0=await prepareFrequency({lock,queries,sourceLoader,lookupStats:scan});
const f1=await prepareFrequency({lock,queries,sourceLoader,lookupStats:indexed,matchMode:'indexed'});
assert.ok(f0.receipts.every(r=>r.availability==='verified'));assert.deepEqual(f0.receipts,f1.receipts);
let intervals=0,positiveReceipts=0;
for(const q of queries){assert.deepEqual(f0.lookup(q),f1.lookup(q));intervals++;positiveReceipts+=f1.lookup(q).status==='confirmed'}
assert.equal(positiveReceipts,0);
console.log(JSON.stringify({predictions:{baseline:{queries:results(a),scoped:scopes},optimized:{queries:results(b),scoped:scopes}},
 retrieval:{states:states.length,wordsByLanguage:Object.fromEntries([...words].map(([l,s])=>[l,s.length])),scanChecks:a.checks,indexedChecks:b.checks,matchedPairs:Object.values(a.results).reduce((n,r)=>n+r.length,0),same:true},
 performance:{scanMs:Number(mid-start)/1e6,indexedMs:Number(end-mid)/1e6,maxRSSKiB:process.resourceUsage().maxRSS},
 frequency:{intervals,verifiedSources:f1.receipts.length,positiveReceipts,scan,indexed,cache:cache.stats,equal:true},
 exactReviewedGraphCoverage:0,independentTestUsed:false}));
