import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync,renameSync} from 'node:fs';
import {join} from 'node:path';
import {readSourceLock,loadSource,findRows,makeRowLookup,sha256} from '../frequency-stage-4.7/sources.mjs';
import {scoreSources} from '../frequency-stage-4.7/scoring.mjs';
const out=process.argv[2];assert.ok(out);mkdirSync(out,{recursive:true});
const raw=readFileSync(new URL('./typed-frequency-queries.json',import.meta.url));
const q=JSON.parse(raw),lock=await readSourceLock(),receipts=[],profiles=[];
assert.equal(lock.sources.length,23);
assert.equal(Object.values(q).reduce((n,r)=>n+r.length,0),123);
const start=performance.now();let lookupChecks=0;
for(const language of Object.keys(q).sort()){
 const words=q[language],sources=lock.sources.filter(s=>s.language===language),obs=new Map(words.map(w=>[w,[]]));
 assert.equal(new Set(words).size,words.length);
 for(const source of sources){
  const r=await loadSource(source,words);assert.equal(r.receipt.availability,'verified');
  assert.equal(r.receipt.records,source.records);receipts.push(r.receipt);
  const lookup=makeRowLookup(r.rows,{mode:'indexed'});
  for(const w of words){
   const rows=lookup([w]);assert.deepEqual(rows,findRows(r.rows,[w]));lookupChecks++;
   const exact=rows.filter(x=>x.match==='exact');
   const upper=exact.length?exact.reduce((s,x)=>s+x.ipm,0):source.coverage==='full'?0:source.coverage==='truncated'?source.cutoffIpm:null;
   obs.get(w).push({sourceId:source.id,sourceSHA256:source.sha256,ipm:[0,upper],rows,scope:'conditional exact spelling contribution; not sense IPM'});
  }
 }
 for(const word of words){
  const observations=obs.get(word);
  profiles.push({language,word,observations,F:scoreSources(sources,observations),A:null,P:null,scope:'proposal or archived reading spelling; no new membership'});
 }
}
assert.equal(receipts.reduce((n,r)=>n+r.records,0),8250110);
const data={schema:'stage61-typed-frequency-capture/1',queriesSHA256:sha256(raw),sourceReceipts:receipts,profiles,lookupChecks,scientificAcceptance:false};
const payload=JSON.stringify(data,null,2)+'\n';writeFileSync(join(out,'profiles.partial'),payload);renameSync(join(out,'profiles.partial'),join(out,'profiles.json'));
const report={schema:data.schema,profiles:profiles.length,observations:profiles.reduce((n,r)=>n+r.observations.length,0),sources:receipts.length,records:8250110,lookupChecks,sha256:sha256(payload),seconds:(performance.now()-start)/1000,peakRSSKiB:process.resourceUsage().maxRSS};
writeFileSync(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
