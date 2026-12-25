import fs from 'node:fs';import assert from 'node:assert/strict';
const R=process.env.GITHUB_WORKSPACE||process.env.INTERAL_REPO,l=process.argv[2],{createCandidateIndexLoader}=await import(R+'/associativvordes/js/candidate-index-loader.js');
const base='staged/search-index',meta=JSON.parse(fs.readFileSync(base+'/'+l+'/staging-manifest.json')),manifest=JSON.parse(fs.readFileSync(R+'/associativvordes/search-index/manifest.json'));manifest.languages={[l]:meta};
const loader=createCandidateIndexLoader({preferStatic:true,fetch:async url=>{const p=String(url).split('/search-index/').pop();const d=p==='manifest.json'?manifest:JSON.parse(fs.readFileSync(base+'/'+p));return {ok:true,json:async()=>d};}});
const old=JSON.parse(fs.readFileSync(l+'.receipt.json')).old;
const file=meta.entry_blocks.find(x=>x.first_id<=old&&x.first_id+x.entries>old);const rows=JSON.parse(fs.readFileSync(base+'/'+file.file)).entries.slice(old-file.first_id);
let success=false;
for(const [word] of rows.slice(0,100)){if(word.length<5)continue;const result=await loader.loadCandidateEntries(l,word,{elementType:'preposition'});const hit=result.find(x=>x.word===word);if(hit){assert.ok(Number.isFinite(hit.frequency_interval.min));console.log(l,'new entry found via actual static lookup',word,hit.frequency_interval);success=true;break;}}
assert.ok(success,'no successful search for a new entry');
