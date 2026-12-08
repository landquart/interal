// Production input adapter and resumable per-source cache. No original data overwritten.
import { createHash, randomUUID } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readFile, mkdir, writeFile, rename, realpath } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { resolve, relative, isAbsolute, join } from 'node:path';
import { buildReconstruction, METHOD_VERSION } from './reconstruction.mjs';
import { makeOriginalAdapter, ADAPTER_VERSION } from './original-adapters.mjs';
const ok=(b,m)=>{if(!b)throw Error(m)};
const sha=b=>createHash('sha256').update(b).digest('hex');
const hex=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
export async function fileSHA256(path){let h=createHash('sha256');for await(let chunk of createReadStream(path))h.update(chunk);return h.digest('hex')}
async function inside(root,path){ok(typeof path==='string'&&!isAbsolute(path),'path must be relative to source root');let p=await realpath(resolve(root,path)),rel=relative(root,p);ok(rel!==''&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel),'path escapes source root');return p}
function proofHashes(x,out=new Set()){if(Array.isArray(x)){for(let v of x)proofHashes(v,out)}else if(x&&typeof x==='object'){if(Object.hasOwn(x,'locator')&&Object.hasOwn(x,'description')&&Object.hasOwn(x,'sha256')){ok(hex(x.sha256),'invalid proof hash');out.add(x.sha256)}for(let v of Object.values(x))proofHashes(v,out)}return out}
function safeFileName(id){return sha(id)+'.json'}
export function manifestFileName(sourceId){return safeFileName(sourceId)}
async function streamOriginal(path,recipe){
  const adapter=makeOriginalAdapter(recipe),input=createReadStream(path,{encoding:'utf8'}),lines=createInterface({input,crlfDelay:Infinity});
  let lineNo=0;try{for await(let line of lines)adapter.accept(line,++lineNo)}finally{lines.close();input.destroy()}
  return adapter.finish();
}
export async function makeReconstructionLoader({sourceRoot,cacheRoot=null,strict=true}){
  let root=await realpath(sourceRoot);if(cacheRoot)await mkdir(cacheRoot,{recursive:true});
  // Called once per approved source by prepareFrequency. Incomplete/missing sources never fall back to legacy aggregates.
  return async(source,queries,stats={})=>{
    const manifestName=safeFileName(source.id);
    let bytes;try{bytes=await readFile(await inside(root,manifestName))}catch(e){if(e.code==='ENOENT')return buildReconstruction(source,null,stats);throw e}
    try{
      const m=JSON.parse(bytes.toString('utf8')),p=m.package;
      ok(m.schema==='interal-original-source-manifest/1'&&p?.sourceId===source.id&&p.sourceSHA256===source.sha256&&p.language===source.language&&p.schema===METHOD_VERSION,'stale source manifest');
      ok(!Object.hasOwn(p,'rows'),'source package rows must derive from verified original file');
      const original=await inside(root,m.originalPath);ok(await fileSHA256(original)===p.originalSHA256,'original checksum mismatch');
      // Verify every evidence receipt against supplied immutable bytes. This establishes provenance,
      // not the truth of a human judgment. Independent review remains required at step 05.
      for(let h of proofHashes({package:p,recipe:m.recipe})){
        if(h===p.originalSHA256)continue;
        ok(Object.hasOwn(m.evidenceFiles??{},h),'missing evidence file '+h);
        let path=await inside(root,m.evidenceFiles[h]);ok(await fileSHA256(path)===h,'evidence checksum mismatch '+h);
      }
      const cacheKey=sha(JSON.stringify([METHOD_VERSION,ADAPTER_VERSION,source.sha256,sha(bytes)]));
      let cached=null,cachePath=cacheRoot?join(cacheRoot,cacheKey+'.json'):null;
      if(cachePath){try{let c=JSON.parse(await readFile(cachePath,'utf8'));if(c.key===cacheKey&&c.payloadSHA256===sha(JSON.stringify(c.payload)))cached=c.payload}catch(e){if(e.code!=='ENOENT'&&!(e instanceof SyntaxError))throw e}}
      let adapted=cached??await streamOriginal(original,m.recipe);
      ok(adapted.receipt.partitionUnit===p.partitionUnit,'original adapter unit mismatch');
      if(m.recipe.format==='conllu'&&p.partitionComplete===true)ok(adapted.receipt.accepted===p.denominator,'CoNLL-U corpus denominator differs from counted tokens');
      // Hash original again after streaming, to detect changes during import.
      if(!cached)ok(await fileSHA256(original)===p.originalSHA256,'original changed during import');
      const loaded=buildReconstruction(source,{...p,rows:adapted.rows},stats);
      if(cachePath&&!cached){const payload={key:cacheKey,payloadSHA256:sha(JSON.stringify(adapted)),payload:adapted};const tmp=cachePath+'.'+randomUUID()+'.tmp';await writeFile(tmp,JSON.stringify(payload),{flag:'wx'});await rename(tmp,cachePath)}
      // Cache hit/miss is not included in deterministic lexical or source receipts.
      stats.cacheHits=(stats.cacheHits??0)+(cached?1:0);stats.cacheMisses=(stats.cacheMisses??0)+(cached?0:1);
      return {...loaded,receipt:{...loaded.receipt,adapter:ADAPTER_VERSION,manifestSHA256:sha(bytes),adapterReceipt:adapted.receipt,cacheKey}};
    }catch(error){if(strict)throw error;let failed=buildReconstruction(source,null,stats);return {...failed,receipt:{...failed.receipt,reason:'invalid_original_manifest',error:String(error)},lookup:()=>({...failed.lookup(),reason:'invalid_original_manifest'})}}
  }
}
