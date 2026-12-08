import assert from 'node:assert/strict';
import {mkdtemp,writeFile,mkdir,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {makeReconstructionLoader,manifestFileName,fileSHA256} from '../reconstruction-io.mjs';
import {readSourceLock} from '../sources.mjs';
const root=await mkdtemp(join(tmpdir(),'interal-reconstruction-')),cache=join(root,'cache'),sourceRoot=join(root,'sources');
const tests=[];async function test(name,fn){try{await fn();tests.push({name,pass:true})}catch(e){tests.push({name,pass:false,error:String(e)})}}
try{
 await mkdir(sourceRoot);await mkdir(cache);
 const lock=await readSourceLock(),s=lock.sources[0],file=join(sourceRoot,'original.tsv'),text='lemma\tpos\tcount\nfixture\tNOUN\t31\nother\tNOUN\t9\n';
 await writeFile(file,text);const hash=createHash('sha256').update(text).digest('hex'),P={sha256:hash,locator:'synthetic fixture',description:'fixture only'};
 const q={language:s.language,lemma:'fixture',pos:'NOUN',lexemeId:'fixture'},manifest={schema:'interal-original-source-manifest/1',originalPath:'original.tsv',package:{schema:'lemma-reconstruction/1',sourceId:s.id,sourceSHA256:s.sha256,language:s.language,originalSHA256:hash,originalURL:'fixture:synthetic',originalVersion:'fixture-v1',denominator:10000000,denominatorProof:P,tokenizationProof:P,partitionUnit:'count',identities:[q],completeLexemes:[{lexemeId:q.lexemeId,proof:P}]},recipe:{format:'table',kind:'native_count',separator:'\t',header:true,keyColumns:['lemma','pos'],valueColumn:'count',formatProof:P,mappings:[{key:['fixture','NOUN'],lexemeId:q.lexemeId,identityProof:P,proof:P}]},evidenceFiles:{}};
 const mp=join(sourceRoot,manifestFileName(s.id));await writeFile(mp,JSON.stringify(manifest));const load=await makeReconstructionLoader({sourceRoot,cacheRoot:cache});
 await test('original file streaming SHA-256',async()=>assert.equal(await fileSHA256(file),hash));
 await test('streaming import and exact source count',async()=>{let stats={},r=await load(s,[q],stats);assert.deepEqual(r.lookup(q).ipm,[3.1,3.1]);assert.equal(r.receipt.observedCount,40);assert.equal(stats.cacheMisses,1)});
 await test('cache resume deterministic receipt and observation',async()=>{let a={},b={},x=await load(s,[q],a),y=await load(s,[q],b);assert.equal(a.cacheHits,1);assert.equal(b.cacheHits,1);assert.deepEqual(x.receipt,y.receipt);assert.deepEqual(x.lookup(q),y.lookup(q))});
 await test('original change invalidates cached evidence',async()=>{await writeFile(file,text+'bad\tNOUN\t99\n');await assert.rejects(load(s,[q],{}),/checksum mismatch/);await writeFile(file,text)});
 await test('missing manifest remains unknown',async()=>{let t=lock.sources[1];assert.deepEqual((await load(t,[],{})).lookup().ipm,[0,null])});
 await test('path escape rejected',async()=>{await writeFile(join(root,'outside.tsv'),text);await writeFile(mp,JSON.stringify({...manifest,originalPath:'../outside.tsv'}));await assert.rejects(load(s,[q],{}),/escapes/);await writeFile(mp,JSON.stringify(manifest))});
 await test('missing evidence fails closed',async()=>{let bad=JSON.parse(JSON.stringify(manifest));bad.package.completeLexemes[0].proof.sha256='b'.repeat(64);await writeFile(mp,JSON.stringify(bad));await assert.rejects(load(s,[q],{}),/missing evidence file/);await writeFile(mp,JSON.stringify(manifest))});
 await test('non-strict batch mode reports invalid evidence as unknown',async()=>{await writeFile(mp,'{broken');let soft=await makeReconstructionLoader({sourceRoot,cacheRoot:cache,strict:false}),r=await soft(s,[q],{});assert.deepEqual(r.lookup(q).ipm,[0,null]);assert.equal(r.receipt.reason,'invalid_original_manifest');await writeFile(mp,JSON.stringify(manifest))});
 console.log(JSON.stringify({tests,passed:tests.filter(t=>t.pass).length,failed:tests.filter(t=>!t.pass).length,memory:process.memoryUsage()},null,2));if(tests.some(t=>!t.pass))process.exitCode=1;
}finally{await rm(root,{recursive:true,force:true})}
