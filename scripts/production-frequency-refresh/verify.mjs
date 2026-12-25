const REPO=process.env.GITHUB_WORKSPACE||process.env.INTERAL_REPO;if(!REPO)throw Error('Set INTERAL_REPO to the input checkout');
import fs from 'node:fs';import readline from 'node:readline';import assert from 'node:assert/strict';
const repo=REPO, data=repo+'/associativvordes/frequency lists';
const {getFrequencyProfile}=await import(REPO+'/associativvordes/js/frequency-loader.js');global.fetch=async url=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(decodeURIComponent(url)))});
const l=process.argv[2],report=JSON.parse(fs.readFileSync(l+'.receipt.json'));let n=0;
for await(const s of readline.createInterface({input:fs.createReadStream(l+'.profiles.ndjson')})){const [id,w,,score,lo,hi]=JSON.parse(s);if(id%50021!==0&&id!==report.old&&id!==report.total-1)continue;const r=await getFrequencyProfile(l,w,{basePath:data});assert.ok(score===null?r.frequency_score===null:Math.abs(score-r.frequency_score)<1e-9);assert.ok(Math.abs(lo-r.frequency_interval.min)<1e-9&&Math.abs(hi-r.frequency_interval.max)<1e-9,w);n++;}console.log(l,n,'runtime profiles agree');
