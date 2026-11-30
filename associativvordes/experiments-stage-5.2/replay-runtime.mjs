import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {collectInputs,readJson,local} from '../integration-stage-4.9/inputs.mjs';
import {discoverDiagnosticFamilies} from '../integration-stage-4.9/discovery.mjs';
import {discoverOptimizedFamilies} from './discovery-runtime.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';
const [snapshot,out]=process.argv.slice(2);
const read=name=>JSON.parse(readFileSync(join(snapshot,name+'.json'),'utf8'));
const modelSearch=read('model-search').payload,expected=read('family-discovery').payload;
const {plans,linguistic:rows,classifier,bindings}=await collectInputs();
const proposals=await readJson(local('../discovery-stage-4.5/model-cache.json'));
const input={plans,rows,classifier,bindings,modelSearch,proposals};
const a=process.hrtime.bigint(),baseline=discoverDiagnosticFamilies(input),b=process.hrtime.bigint(),optimized=discoverOptimizedFamilies(input),c=process.hrtime.bigint();
assert.deepEqual(baseline,expected);
assert.deepEqual(optimized.discovery,baseline);
const report={schema:'interal-stage52-iterative-discovery/1',sourceFingerprint:baseline.sourceFingerprint,
 sameCandidatesAndPaths:true,plans:baseline.families.length,
 buckets:baseline.families.reduce((n,f)=>n+f.candidates.length,0),
 processedTasks:baseline.families.reduce((n,f)=>n+f.processed,0),
 paths:baseline.families.reduce((n,f)=>n+f.paths.length,0),
 stats:optimized.searchStats,independentTestUsed:false,productionChanged:false};
atomic(out,report);
writeFileSync(out+'.performance.json',JSON.stringify({baselineMs:Number(b-a)/1e6,optimizedMs:Number(c-b)/1e6,maxRSSKiB:process.resourceUsage().maxRSS})+'\n');
console.log(JSON.stringify(report));
