import assert from 'node:assert/strict';
import { readFile,rm } from 'node:fs/promises';
import { join } from 'node:path';
import { compileIndexFrequencyProfile,validIndexFrequency } from '../associativvordes/js/index-frequency-profile.js';
import { CATEGORY_ORDER,LANGUAGE_SOURCES } from '../associativvordes/js/config-frequency-sources.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';
import { ipmToScore,getFrequencyProfile,clearFrequencyCacheForTests,isIncompleteFrequencySource } from '../associativvordes/js/frequency-loader.js';
import { selectHighestFrequencyPerModel } from '../associativvordes/js/candidate-model-family.js';
import { selectFrequencyCertifiedFinalModels } from '../associativvordes/js/index-frequency-selection.js';
import { main as buildIndex } from '../scripts/build-associative-candidate-index.mjs';
import { buildStaticSearchIndex } from '../scripts/build-associative-static-search-index.mjs';
import { validateStaticSearchIndex } from '../scripts/validate-associative-static-search-index.mjs';
import { createCandidateIndexLoader } from '../associativvordes/js/candidate-index-loader.js';
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8, a+' != '+b);
const lock=JSON.parse(await readFile('associativvordes/frequency-stage-4.7/source-lock.json','utf8'));
assert.equal(lock.sources.length,23);
for(const source of lock.sources){
  const file=source.id.split('/').at(-1);
  assert.notEqual(source.coverage,'complete');
  assert.equal(isIncompleteFrequencySource(file,file),true);
}
for(const language of Object.keys(LANGUAGE_SOURCES)){
  const ids=CATEGORY_ORDER.flatMap(c=>(LANGUAGE_SOURCES[language][c]??[]).map(s=>normalizeLanguageSource(c,s).sourceId));
  const values=Object.fromEntries(ids.map(id=>[id,10]));
  const exact=compileIndexFrequencyProfile(language,ids)(values);
  near(exact.frequency_score,ipmToScore(10));
  near(exact.frequency_interval.min,exact.frequency_interval.max);
  const partial=compileIndexFrequencyProfile(language,[])(Object.fromEntries(ids.slice(0,1).map(id=>[id,10])));
  assert.equal(partial.frequency_score,null);
  assert.ok(partial.frequency_interval.min<partial.frequency_interval.max);
  assert.deepEqual(Object.values(partial.category_breakdown).flatMap(b=>b.source_ids),ids);
  near(Object.values(partial.category_breakdown).reduce((s,b)=>s+b.category_weight,0),1);
}
assert.equal(validIndexFrequency(null,undefined),false);
assert.equal(validIndexFrequency(null,{min:20,max:10}),false);
assert.equal(validIndexFrequency(30,{min:20,max:40}),false);
assert.equal(validIndexFrequency(null,{min:20,max:40}),true);
const candidates=[
  {word:'rooted',model_key:'same',frequency_score:50,search_form:'rooted'},
  {word:'rooting',model_key:'same',frequency_score:null,frequency_interval:{min:10,max:80},search_form:'rooting'}
];
// Real parser may distinguish -ed and -ing. Use the same parsed model for
// synthetic competing entries without relying on fabricated linguistic evidence.
const sameModel=candidates.map((c,i)=>({...c,word:'rooted',search_form:'rooted',rank:i+1}));
const grouped=selectHighestFrequencyPerModel(sameModel,'root','en');
assert.equal(grouped.candidates.length,2);
assert.equal(grouped.dropped.length,0);
assert.ok(grouped.candidates.every(c=>c.frequency_review_required));
assert.equal(selectFrequencyCertifiedFinalModels(grouped.candidates.map(c=>({...c,final_score:80}))).length,0);
const run='.tmp/index-frequency-roster-'+process.pid;
try{
  const input='tests/fixtures/associative-frequency', legacy=join(run,'legacy'), output=join(run,'static');
  const manifest=await buildIndex(['--languages=en','--input-root='+input,'--output-root='+legacy,'--max-records=5000']);
  const before=JSON.parse(await readFile(join(legacy,'en/a.json'),'utf8')).find(x=>x.normalized==='alternative');
  assert.equal(before.frequency_score,null);
  assert.ok(before.frequency_interval.max>before.frequency_interval.min);
  assert.equal(manifest.languages.en.frequency_profile_version,'table-roster-1');
  const savedFetch=globalThis.fetch;
  try{
    globalThis.fetch=async url=>{
      const file=decodeURIComponent(String(url).split('/').pop());
      return {ok:true,json:async()=>JSON.parse(await readFile(join(input,'en',file),'utf8'))};
    };
    clearFrequencyCacheForTests();
    const direct=await getFrequencyProfile('en','alternative');
    assert.equal(direct.frequency_score,before.frequency_score);
    near(direct.frequency_interval.min,before.frequency_interval.min);
    near(direct.frequency_interval.max,before.frequency_interval.max);
  }finally{globalThis.fetch=savedFetch;clearFrequencyCacheForTests();}
  await buildStaticSearchIndex({language:'en',inputRoot:legacy,outputRoot:output,blockSize:128,bucketCount:16});
  const validation=await validateStaticSearchIndex({indexRoot:output,languages:['en'],strict:true});
  assert.equal(validation.valid,true,validation.errors.join('\n'));
  const loader=createCandidateIndexLoader({searchBaseUrl:'./search-index/',legacyBaseUrl:'./missing-index/',fetch:async url=>{
    try{const data=JSON.parse(await readFile(join(output,String(url).replace(/^\.\/search-index\//,'')),'utf8'));return {ok:true,status:200,json:async()=>data}}
    catch{return {ok:false,status:404,json:async()=>null}}
  }});
  const after=(await loader.loadCandidateEntries('en','alter')).find(x=>x.normalized==='alternative');
  assert.ok(after);
  assert.equal(after.frequency_score,null);
  assert.deepEqual(after.frequency_interval,before.frequency_interval);
  assert.deepEqual(after.category_breakdown,before.category_breakdown);
  assert.deepEqual(after.sources,before.sources);
}finally{await rm(run,{recursive:true,force:true});}
console.log('All six source rosters, uncertainty ranking, direct/legacy/static index parity passed.');
