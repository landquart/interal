// Controlled replay using historical Git blobs, not synthetic source values.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile,writeFile,unlink } from 'node:fs/promises';
import { getFrequencyProfile,clearFrequencyCacheForTests } from '../associativvordes/js/frequency-loader.js';
import { compileIndexFrequencyProfile } from '../associativvordes/js/index-frequency-profile.js';
import { LANGUAGE_SOURCES,CATEGORY_ORDER } from '../associativvordes/js/config-frequency-sources.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';
const pin='e924caed1e6944ef286ecb15d41b916214033267';
const root='associativvordes/';
const folder=root+'audit/experimental-index/ipm-source-repair-results/final-source-lock-audit-20261211/';
const historicalFile=root+'js/.historical-ipm-replay-'+process.pid+'.js';
const gitRead=path=>execFileSync('git',['show',pin+':'+path],{maxBuffer:256*1024*1024});
const originalFetch=globalThis.fetch;
const summary=[];
await writeFile(historicalFile,gitRead(root+'js/frequency-loader.js'));
try {
  const old=await import('../'+historicalFile);
  for(const [language,manifests,expected] of [['ru',['rnc','ruwac'],620],['fr',['lexique383','lexik'],null]]){
    const words=new Map();
    for(const manifest of manifests){
      const rows=(await readFile(folder+manifest+'-acquisition.tsv','utf8')).trimEnd().split(/\r?\n/).slice(1);
      for(const row of rows){const [id,word]=row.split('\t');words.set(id,word);}
    }
    if(expected!==null)assert.equal(words.size,expected);
    const tables=new Map(),ids=[];
    for(const category of CATEGORY_ORDER)for(const source of LANGUAGE_SOURCES[language][category]){
      const {fileName,sourceId}=normalizeLanguageSource(category,source);
      tables.set(fileName,JSON.parse(gitRead(root+'frequency lists/'+language+'/'+fileName).toString('utf8')));
      ids.push(sourceId);
    }
    globalThis.fetch=async url=>({ok:true,json:async()=>tables.get(decodeURIComponent(String(url).split('/').pop()))});
    clearFrequencyCacheForTests();old.clearFrequencyCacheForTests();
    const indexed=compileIndexFrequencyProfile(language,ids);
    let restoredLower=0,positiveLower=0,unknown=0;
    for(const [id,word] of words){
      const before=await old.getFrequencyProfile(language,word);
      const after=await getFrequencyProfile(language,word);
      const obs=Object.fromEntries(Object.values(after.category_breakdown).flatMap(b=>b.source_ids.map((s,i)=>[s,b.ipm_values[i]]).filter(([,v])=>v!==null)));
      assert.deepEqual(indexed(obs).combined_ipm_interval,after.combined_ipm_interval,id);
      const bounds=after.combined_ipm_interval;
      assert.ok(bounds && bounds.min>=0,id);
      if(bounds.min>0)positiveLower++;
      if(after.combined_ipm===null)unknown++;
      if(before.combined_ipm>0 && after.combined_ipm===null){
        assert.ok(bounds.min>0,id);
        assert.ok(Math.abs(bounds.min-before.combined_ipm)<1e-8,id+' historical point differs from lower bound');
        restoredLower++;
      }
    }
    if(language==='ru')assert.equal(restoredLower,380);
    summary.push({language,lexemes:words.size,historical_positive_now_visible_as_lower_bound:restoredLower,positive_lower:positiveLower,exact_unknown:unknown});
  }
  console.log(JSON.stringify({pin,summary},null,2));
}finally{globalThis.fetch=originalFetch;clearFrequencyCacheForTests();await unlink(historicalFile);}
