import assert from 'node:assert/strict';
import { aggregateIpmFromBreakdown, categoryIpmInterval } from '../associativvordes/js/ipm-aggregate.js';
import { compileIndexFrequencyProfile } from '../associativvordes/js/index-frequency-profile.js';
import { getFrequencyProfile, clearFrequencyCacheForTests, ipmToScore } from '../associativvordes/js/frequency-loader.js';
import { LANGUAGE_SOURCES, CATEGORY_ORDER } from '../associativvordes/js/config-frequency-sources.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';
import { formatIpmInterval, renderCandidateEvidenceDetails } from '../associativvordes/js/render-results.js';
const near = (a,b) => assert.ok(Math.abs(a-b)<1e-9, a+' != '+b);
const category = (weight, intervals) => ({category_weight:weight,files_count:intervals.length,ipm_intervals:intervals});
assert.deepEqual(aggregateIpmFromBreakdown({}),{combined_ipm:null,combined_ipm_interval:null});
assert.deepEqual(categoryIpmInterval(category(1,[{min:10,max:10},{min:0,max:2}])),{min:5,max:6});
assert.deepEqual(aggregateIpmFromBreakdown({a:category(1,[{min:10,max:10},{min:0,max:2}])}),{combined_ipm:null,combined_ipm_interval:{min:5,max:6}});
assert.deepEqual(aggregateIpmFromBreakdown({a:category(0.5,[{min:10,max:10}])}),{combined_ipm:null,combined_ipm_interval:null});
assert.deepEqual(aggregateIpmFromBreakdown({a:category(1,[{min:0,max:0}])}),{combined_ipm:0,combined_ipm_interval:{min:0,max:0}});
assert.equal(formatIpmInterval({min:0.062255,max:null}),'≥ 0.062255');
assert.equal(formatIpmInterval({min:5,max:6}),'5–6');
assert.equal(formatIpmInterval({min:0,max:0}),'0');
// Historical reported values are fixtures here; the separate Git replay checks real source bytes.
const saved=globalThis.fetch;
try {
  for(const lang of Object.keys(LANGUAGE_SOURCES)){
    const ids=CATEGORY_ORDER.flatMap(c=>LANGUAGE_SOURCES[lang][c].map(s=>normalizeLanguageSource(c,s).sourceId));
    for(const mode of ['partial','exact','zero','unavailable']){
      clearFrequencyCacheForTests();
      const observations=mode==='partial'?{[ids[0]]:10}:mode==='unavailable'?{}:Object.fromEntries(ids.map(id=>[id,mode==='zero'?0:10]));
      const available=mode==='unavailable'?[]:ids;
      const indexed=compileIndexFrequencyProfile(lang,available)(observations);
      globalThis.fetch=async url=>{
        const file=decodeURIComponent(String(url).split('/').pop());
        const id=ids.find(x=>x.endsWith('/'+file));
        return available.includes(id)?{ok:true,json:async()=>({control:1,...(Object.hasOwn(observations,id)?{word:observations[id]}:{})})}:{ok:false,status:404};
      };
      const direct=await getFrequencyProfile(lang,'word');
      assert.deepEqual(direct.combined_ipm_interval,indexed.combined_ipm_interval);
      assert.equal(direct.combined_ipm,indexed.combined_ipm);
      assert.equal(direct.frequency_score,indexed.frequency_score);
      if(mode==='partial'){
        assert.equal(direct.combined_ipm,null);
        assert.ok(direct.combined_ipm_interval.min>0);
        assert.equal(direct.combined_ipm_interval.max,null);
        assert.ok(renderCandidateEvidenceDetails({frequencyProfile:direct}).includes('≥ '));
      }else if(mode==='unavailable'){
        assert.deepEqual(direct.combined_ipm_interval,{min:0,max:null});
        assert.equal(direct.combined_ipm,null);
      }else{
        near(direct.combined_ipm,mode==='zero'?0:10);
        near(direct.frequency_score,ipmToScore(mode==='zero'?0:10));
      }
    }
  }
  const ids=CATEGORY_ORDER.flatMap(c=>LANGUAGE_SOURCES.ru[c].map(s=>normalizeLanguageSource(c,s).sourceId));
  const p=compileIndexFrequencyProfile('ru',ids)({[ids[0]]:0.006538,[ids[2]]:0.180227});
  near(p.combined_ipm_interval.min,0.062255);
  assert.equal(p.combined_ipm_interval.max,null);
  assert.equal(p.frequency_score,null);
  assert.equal(p.combined_ipm,null);
}finally{globalThis.fetch=saved;clearFrequencyCacheForTests();}
console.log('Aggregate IPM bounds, six language rosters, direct/index parity, exact zero, unavailable source and display passed.');
