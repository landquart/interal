import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,appendFileSync,mkdirSync,renameSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {readSourceLock,sha256,makeRowLookup} from '../frequency-stage-4.7/sources.mjs';
import {scoreSources} from '../frequency-stage-4.7/scoring.mjs';
import {batchSearch} from '../experiments-stage-5.2/search.mjs';
import {approximateLimit,letters} from '../national-correspondence-stage-4.4/search.mjs';
const [language,dir,anchorFile]=process.argv.slice(2);
assert.ok(['en','de','fr','es','it','ru'].includes(language));mkdirSync(dir,{recursive:true});
const manifest=JSON.parse(readFileSync(new URL('./register-queries.json',import.meta.url)));
const queries=manifest.forms;assert.equal(queries.length,75);
const table=JSON.parse(readFileSync(new URL('../national-correspondence-stage-4.4/search-projections.json',import.meta.url))).crossScript;
function keys(form){let out=[''];for(const c of form.toLowerCase()){if(!table.letters[c])return [];out=out.flatMap(x=>table.letters[c].map(y=>x+y));}return [...new Set(out)].sort();}
const states=queries.flatMap(q=>[
 ...['exact','approximate'].filter(mode=>mode==='exact'||approximateLimit(letters(q).length)!==null).map(mode=>({id:q+'/'+mode,query:q,language,form:q,mode,bit:mode==='exact'?1:2})),
 ...(language==='ru'?keys(q).map((form,i)=>({id:q+'/cross/'+i,query:q,language,form,mode:'exact',bit:4})):[])
]);
const native=readFileSync(anchorFile,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse).filter(x=>x.language===language);
const fold=w=>w.normalize('NFC').toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');
const wanted=new Set(native.map(x=>fold(x.form)));
const lock=await readSourceLock(),sources=lock.sources.filter(s=>s.language===language),words=new Set(),receipts=[],lookups=new Map(),start=performance.now();
for(const source of sources){
 const raw=readFileSync(new URL('../frequency lists/'+source.id,import.meta.url));
 assert.equal(raw.length,source.bytes);assert.equal(sha256(raw),source.sha256);
 let records=0;const data=JSON.parse(raw),matched=[];
 for(const [rank,entry] of Object.entries(data)){
  assert.match(rank,/^\d+$/);const pairs=Object.entries(entry);assert.equal(pairs.length,1);
  const [[word,ipm]]=pairs;assert.ok(word.trim()&&typeof ipm==='number'&&Number.isFinite(ipm)&&ipm>=0);
  words.add(word.normalize('NFC'));records++;
  if(wanted.has(fold(word)))matched.push({rank,spelling:word,ipm});
 }
 assert.equal(records,source.records);
 receipts.push({id:source.id,sha256:source.sha256,records,matched:matched.length,availability:'verified'});
 lookups.set(source.id,makeRowLookup(matched,{mode:'indexed'}));
}
const freq=join(dir,language+'-native-frequency.jsonl'),ft=freq+'.partial';
assert.ok(!existsSync(freq)&&!existsSync(ft));let found=0,exactSources=0;
writeFileSync(ft,'',{flag:'wx'});
for(const n of native){
 let exact=false;
 const observations=sources.map(s=>{
  const rows=lookups.get(s.id)([n.form]);const same=rows.filter(r=>r.match==='exact');
  if(same.length){exact=true;exactSources++;}
  // Exact-spelling IPM is not a disambiguated sense IPM. Lower bound remains 0.
  // Case/diacritic variants are retained, never silently allocated to the native record.
  const upper=same.length?same.reduce((a,r)=>a+r.ipm,0):s.coverage==='full'?0:s.coverage==='truncated'?s.cutoffIpm:null;
  return {sourceId:s.id,sourceSHA256:s.sha256,ipm:[0,upper],scope:'conditional exact spelling contribution',rows};
 });
 if(exact)found++;
 const conditional=scoreSources(sources,observations);
 appendFileSync(ft,JSON.stringify({...n,observations,conditionalF:conditional,frequencyStatus:'sense_unresolved',A:null,P:null,membership:'not_assessed'})+'\n');
}
renameSync(ft,freq);
const list=[...words].sort();words.clear();const file=join(dir,language+'.jsonl'),tmp=file+'.partial';
assert.ok(!existsSync(file)&&!existsSync(tmp));writeFileSync(tmp,'',{flag:'wx'});
const counts=Object.fromEntries(queries.map(q=>[q,{exact:0,approximate:0,cross:0,union:0}]));
const h=createHash('sha256');let fullChecks=0,oracleChecks=0,indexedOracleChecks=0,oracleWords=0,oraclePairs=0;
const started=performance.now();
for(let i=0;i<list.length;i+=2048){
 const chunk=list.slice(i,i+2048),run=batchSearch(states,new Map([[language,chunk]]));fullChecks+=run.checks;
 const sample=chunk.filter(w=>createHash('sha256').update(language+'\0'+w).digest().readUInt16BE(0)<66);
 if(sample.length){
  const w=new Map([[language,sample]]),a=batchSearch(states,w,{indexed:false}),b=batchSearch(states,w);
  assert.deepEqual(a.results,b.results);oracleChecks+=a.checks;indexedOracleChecks+=b.checks;oracleWords+=sample.length;
  oraclePairs+=Object.values(a.results).reduce((n,r)=>n+r.length,0);
 }
 const pairs=new Map(queries.map(q=>[q,new Map()]));
 for(const s of states)for(const hit of run.results[s.id]){
  const m=pairs.get(s.query);m.set(hit.word,(m.get(hit.word)??0)|s.bit);
 }
 let b='';
 for(const q of queries)for(const [word,mask] of [...pairs.get(q)].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0)){
  const c=counts[q];c.exact+=Number(!!(mask&1));c.approximate+=Number(!!(mask&2));c.cross+=Number(!!(mask&4));c.union++;
  b+=JSON.stringify([q,word,mask])+'\n';
 }
 h.update(b);appendFileSync(tmp,b);
}
renameSync(tmp,file);
const receipt={schema:'stage61-register-search/1',language,sourceReceipts:receipts,words:list.length,states:states.length,counts,sha256:h.digest('hex'),fullChecks,oracleWords,oracleChecks,indexedOracleChecks,oraclePairs,oracleEquivalent:true,
 nativeCandidates:native.length,nativeWithExactFrequency:found,nativeExactSourceObservations:exactSources,nativeFrequencySHA256:sha256(readFileSync(freq)),membershipClaims:0,independentTestUsed:false,
 totalMs:performance.now()-start,searchMs:performance.now()-started,maxRSSKiB:process.resourceUsage().maxRSS};
writeFileSync(join(dir,language+'-receipt.json'),JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({...receipt,counts:undefined,candidatePairs:Object.values(counts).reduce((n,r)=>n+r.union,0)}));
