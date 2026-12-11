import assert from 'node:assert/strict';
import { getFrequencyProfile, clearFrequencyCacheForTests, normalizeFrequencyData, isIncompleteFrequencySource, ipmToScore } from '../associativvordes/js/frequency-loader.js';
import { LANGUAGE_SOURCES, CATEGORY_ORDER } from '../associativvordes/js/config-frequency-sources.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';

const audited = new Set([
  'rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json',
  'ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json',
  'lexique383.livres.lemma.cleaned_ipm6.json',
  'lexik.wikipedia.lemma.cleaned_ipm6.json'
]);
assert.deepEqual([...normalizeFrequencyData([{word:'observed',ipm:2},{word:'zero',ipm:0},{word:'missing',ipm:null},{word:'blank',ipm:' '},{word:'bool',ipm:false}])], [['observed',2],['zero',0]]);
for (const file of audited) assert.equal(isIncompleteFrequencySource(file,file),true);
assert.equal(isIncompleteFrequencySource('full.json','full.json'),false);
assert.equal(isIncompleteFrequencySource({file:'fixture.json',complete:false},'fixture.json'),true);
const originalFetch=globalThis.fetch;
let mode='missing';
globalThis.fetch=async url=>{
  const file=decodeURIComponent(String(url).split('/').pop());
  const rows=mode==='empty' && audited.has(file)?{}:{
    '1':{word:'control',ipm:12},
    ...(mode==='positive'||!audited.has(file)?{'2':{word:'testword',ipm:9}}:{}),
    ...(mode==='zero'?{'3':{word:'testword',ipm:0}}:{})
  };
  return {ok:true,json:async()=>rows};
};
try {
  for (const language of ['ru','fr']) {
    for (mode of ['missing','positive','zero','empty']) {
      clearFrequencyCacheForTests();
      const p=await getFrequencyProfile(language,'testword');
      let auditedCount=0;
      for (const category of CATEGORY_ORDER) {
        const descriptors=(LANGUAGE_SOURCES[language][category]??[]).map(s=>normalizeLanguageSource(category,s));
        if(!descriptors.length) continue;
        const b=p.category_breakdown[category];
        assert.equal(b.files_count,descriptors.length);
        for(let i=0;i<descriptors.length;i++) {
          const isAudited=audited.has(descriptors[i].fileName);
          if(isAudited) auditedCount++;
          const expected=mode==='zero'?0:isAudited&&mode!=='positive'?null:9;
          assert.equal(b.ipm_values[i],expected, language+'/'+descriptors[i].fileName+'/'+mode);
          assert.deepEqual(b.ipm_intervals[i],{min:expected??0,max:expected});
        }
      }
      assert.equal(auditedCount,2);
      assert.ok(Math.abs(Object.values(p.category_breakdown).reduce((s,b)=>s+b.category_weight,0)-1)<1e-10);
      if(mode==='missing'||mode==='empty'){
        assert.equal(p.frequency_score,null);
        assert.equal(p.combined_ipm,null);
        assert.ok(p.combined_ipm_interval.min > 0);
        assert.equal(p.combined_ipm_interval.max,null);
        assert.ok(p.frequency_interval.max>p.frequency_interval.min);
      }else{
        assert.ok(Math.abs(p.frequency_score-ipmToScore(mode==='zero'?0:9))<1e-10);
        assert.ok(Math.abs(p.combined_ipm-(mode==='zero'?0:9))<1e-10);
        assert.equal(p.combined_ipm_interval.min,p.combined_ipm_interval.max);
      }
    }
  }
} finally { globalThis.fetch=originalFetch; clearFrequencyCacheForTests(); }
console.log('Four audited incomplete frequency sources: missing, observed, explicit zero and invalid-table cases passed.');
