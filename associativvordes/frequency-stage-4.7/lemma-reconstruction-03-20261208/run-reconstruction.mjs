// Batch stage 4.7 profile construction. No canonical index edits.
import {readFile,writeFile,rename} from 'node:fs/promises';
import {randomUUID} from 'node:crypto';
import {readSourceLock} from '../sources.mjs';
import {makeReconstructionLoader} from '../reconstruction-io.mjs';
import {prepareFrequency} from '../engine.mjs';
import {stable} from '../../lexical-identity-stage-4.2/identity.mjs';
const [sourceRoot,queryFile,out,cacheRoot]=process.argv.slice(2);
if(!sourceRoot||!queryFile||!out||!cacheRoot)throw Error('Usage: node run-reconstruction.mjs SOURCE_ROOT QUERIES_JSON OUT_JSON CACHE_ROOT');
const parsed=JSON.parse(await readFile(queryFile,'utf8')),queries=Array.isArray(parsed)?parsed:parsed.queries;
if(!Array.isArray(queries))throw Error('expected JSON array of stage 4.7 scope queries');
const lock=await readSourceLock(),lookupStats={},reconstructionLoader=await makeReconstructionLoader({sourceRoot,cacheRoot,strict:false});
const result=await prepareFrequency({lock,queries,reconstructionLoader,lookupStats});
const profiles=queries.map(q=>result.lookup(q)).sort((a,b)=>a.scope<b.scope?-1:a.scope>b.scope?1:0);
const statuses={};for(let p of profiles)for(let o of p.observations)statuses[o.reconstructionStatus]=(statuses[o.reconstructionStatus]??0)+1;
const payload={schema:'interal-stage47-reconstructed-profiles/1',receipts:result.receipts,profiles,statuses};
const tmp=out+'.'+randomUUID()+'.tmp';await writeFile(tmp,stable(payload)+'\n',{flag:'wx'});await rename(tmp,out);
console.log(JSON.stringify({queries:queries.length,statuses,lookupStats,memory:process.memoryUsage()},null,2));
