#!/usr/bin/env node
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { basename } from 'node:path';
import { normalizeFrequencyData, normalizeWord, getFrequencyProfile, clearFrequencyCacheForTests } from '../associativvordes/js/frequency-loader.js';
import { LANGUAGE_SOURCES, CATEGORY_ORDER } from '../associativvordes/js/config-frequency-sources.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';

const evidence=JSON.parse(await readFile('associativvordes/audit/experimental-index/ipm-source-repair-results/d344-original-list-forensics-20261211.json','utf8'));
const report=[];
const savedFetch=globalThis.fetch;
globalThis.fetch=async url=>{
  const parts=String(url).split('/');
  const path='associativvordes/frequency lists/'+decodeURIComponent(parts.at(-2))+'/'+decodeURIComponent(parts.at(-1));
  return {ok:true,json:async()=>JSON.parse(await readFile(path,'utf8'))};
};
try {
  for(const s of evidence.reports){
    const bytes=await readFile(s.source_path);
    const sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
    assert.equal(sha,s.identical_git_blob,s.name+' original file changed');
    const data=JSON.parse(bytes.toString('utf8'));
    const map=normalizeFrequencyData(data);
    assert.equal(map.size,s.unique_positive_keys);
    let checked=0;
    for(const row of Object.values(data))for(const [head,ipm] of Object.entries(row)){
      assert.ok(typeof ipm==='number' && ipm>0);
      assert.equal(map.get(normalizeWord(head)),ipm,s.name+'/'+head);
      checked++;
    }
    assert.equal(checked,s.source_rows);
    const language=s.source_path.split('/').at(-2);
    const file=basename(s.source_path);
    const category=CATEGORY_ORDER.find(c=>(LANGUAGE_SOURCES[language][c]??[]).some(x=>normalizeLanguageSource(c,x).fileName===file));
    assert.ok(category);
    const sourceId=normalizeLanguageSource(category,file).sourceId;
    let residualChecks=0;
    for(const row of s.results){
      const lookups=new Set([row.recorded_word,...(row.registered_head_lookups??[]).map(x=>x[0])]);
      for(const lookup of lookups){
        const p=await getFrequencyProfile(language,lookup);
        const b=p.category_breakdown[category];
        const i=b.source_ids.indexOf(sourceId);
        assert.ok(i>=0);
        assert.equal(b.ipm_values[i],null,s.name+'/'+row.lexeme_id+'/'+lookup);
        assert.deepEqual(b.ipm_intervals[i],{min:0,max:null});
        residualChecks++;
      }
    }
    report.push({name:s.name,original_blob:sha,positive_ipm_preserved:checked,residual_pairs:s.results.length,residual_lookups:residualChecks});
  }
} finally {globalThis.fetch=savedFetch;clearFrequencyCacheForTests();}
assert.equal(report.reduce((a,b)=>a+b.positive_ipm_preserved,0),388613);
assert.equal(report.reduce((a,b)=>a+b.residual_pairs,0),736);
console.log(JSON.stringify({checkpoint:'D347',scope:'legacy source lookup, not corpus or lexical frequency recovery',source_roster_unchanged:true,report},null,2));
