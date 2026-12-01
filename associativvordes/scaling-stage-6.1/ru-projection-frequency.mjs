import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import {readSourceLock,sha256} from '../frequency-stage-4.7/sources.mjs';
import {scoreSources} from '../frequency-stage-4.7/scoring.mjs';
const [input,out]=process.argv.slice(2);mkdirSync(out,{recursive:true});
const table=Object.fromEntries([...('абвгдежзийклмнопрстуфхцчшыэ')].map((c,i)=>[c,[...('abvgdežzijklmnoprstufxcčšyè')][i]]));
Object.assign(table,{'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'});assert.equal(Object.keys(table).length,33);
function project(w){w=w.normalize('NFC');return [...w].every(c=>Object.hasOwn(table,c)||'- '.includes(c))?[...w].map(c=>table[c]??c).join(''):null;}
const native=readFileSync(input,'utf8').trim().split('\n').map(JSON.parse);assert.equal(native.length,383);
const wanted=new Set(native.map(x=>x.form.normalize('NFC')));const lock=await readSourceLock(),sources=lock.sources.filter(s=>s.language==='ru');
const results=new Map();const receipts=[];let total=0;const start=performance.now();
for(const source of sources){
 const raw=readFileSync(new URL('../frequency lists/'+source.id,import.meta.url));assert.equal(raw.length,source.bytes);assert.equal(sha256(raw),source.sha256);
 let records=0,matched=0;const rows=new Map();
 for(const [rank,entry] of Object.entries(JSON.parse(raw))){
  assert.match(rank,/^\d+$/);const pairs=Object.entries(entry);assert.equal(pairs.length,1);const [[word,ipm]]=pairs;assert.ok(Number.isFinite(ipm)&&ipm>=0);
  const k=project(word);records++;
  if(k!==null&&wanted.has(k)){if(!rows.has(k))rows.set(k,[]);rows.get(k).push({rank,spelling:word,ipm});matched++;}
 }
 assert.equal(records,source.records);total+=records;receipts.push({sourceId:source.id,sha256:source.sha256,records,matched});results.set(source.id,rows);
}
let any=0,obs=0,lines='';
for(const n of native){
 let found=false;
 const observations=sources.map(s=>{
  const rows=results.get(s.id).get(n.form.normalize('NFC'))??[];if(rows.length){found=true;obs++;}
  // Exact source-projection spelling candidates only: possible IPM contributions,
  // never assigned to the native lexical ID or its sense.
  const upper=rows.length?rows.reduce((a,r)=>a+r.ipm,0):null;
  return {sourceId:s.id,sourceSHA256:s.sha256,ipm:[0,upper],rows,scope:'source transliteration spelling proposal'};
 });
 if(found)any++;
 lines+=JSON.stringify({...n,observations,conditionalF:scoreSources(sources,observations),frequencyStatus:'identity_and_sense_unresolved',A:null,P:null,membership:'not_assessed'})+'\n';
}
writeFileSync(join(out,'ru-projected-frequency.jsonl'),lines,{flag:'wx'});
const report={schema:'stage61-ru-source-projection-frequency/1',source:'EtymDB pinned rawtranslitterate, modern lowercase subset',sourceBlob:'502b2eade50199d63925231035227d57b8170125',nativeCandidates:native.length,nativeWithSourceProjection:any,sourceObservations:obs,sourceRecords:total,receipts,sha256:sha256(lines),seconds:(performance.now()-start)/1000,maxRSSKiB:process.resourceUsage().maxRSS,confirmedMemberships:0};
writeFileSync(join(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(report));
