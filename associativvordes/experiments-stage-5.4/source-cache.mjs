import assert from 'node:assert/strict';
import {loadSource} from '../frequency-stage-4.7/sources.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
const fold=s=>s.normalize('NFC').toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');
// Run-local only, scoped to immutable source bytes. Never reuse across a
// new source revision or a mutable corpus refresh. Cache requested rows,
// not all corpus records. Fresh reads verify full size and SHA every time.
export function makeSourceCache({loader=loadSource}={}){
 const cache=new Map(),stats={requests:0,reads:0,hits:0,bytesVerified:0,retainedRows:0};
 return {stats,async load(source,forms,directory){
  stats.requests++;const id=stable([source,directory??null]),wanted=new Set(forms.map(fold));
  let item=cache.get(id);
  if(item&&[...wanted].every(x=>item.forms.has(x)))stats.hits++;
  else{
   const union=new Set([...(item?.forms??[]),...wanted]);
   const data=await loader(source,[...union],directory);
   assert.equal(data.receipt.sourceId,source.id);assert.equal(data.receipt.sha256,source.sha256);
   stats.reads++;if(data.receipt.availability==='verified')stats.bytesVerified+=source.bytes;
   item={forms:union,data};cache.set(id,item);
   stats.retainedRows=[...cache.values()].reduce((n,r)=>n+r.data.rows.length,0);
  }
  return {receipt:structuredClone(item.data.receipt),rows:item.data.rows.filter(r=>wanted.has(fold(r.spelling))).map(r=>({...r}))};
 }};
}
