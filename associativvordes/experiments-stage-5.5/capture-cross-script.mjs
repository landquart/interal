// Query-only source retrieval. Never reads evaluation member or sense records.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,appendFileSync,mkdirSync,renameSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {readSourceLock,sha256} from '../frequency-stage-4.7/sources.mjs';
import {batchSearch} from '../experiments-stage-5.2/search.mjs';
import {approximateLimit,letters} from '../national-correspondence-stage-4.4/search.mjs';
const [workload,language,dir]=process.argv.slice(2);
assert.equal(language,'ru');
// Existing frozen 4.4/4.5 sound-key table, exact search proposals only.
const table=JSON.parse(readFileSync(new URL('../national-correspondence-stage-4.4/search-projections.json',import.meta.url))).crossScript;
function keys(form){let out=[''];for(const c of form.toLowerCase()){if(!table.letters[c])return [];out=out.flatMap(x=>table.letters[c].map(y=>x+y));}return [...new Set(out)].sort();}
assert.ok(['en','de','fr','es','it','ru'].includes(language));mkdirSync(dir,{recursive:true});
const bytes=readFileSync(workload),input=JSON.parse(bytes);assert.equal(input.schema,'stage55-source-only-queries/1');assert.equal(input.mode,'internal_validation');
assert.equal(input.independentTestUsed,false);
const queries=input.queries.filter(q=>q.language===language);assert.equal(queries.length,28);
const states=queries.flatMap(q=>keys(q.element).map((form,i)=>({id:q.id+'/cross-script/'+i,query:q.id,language,form,mode:'exact'})));
const lock=await readSourceLock(),words=new Set(),sources=[],start=performance.now();
for(const source of lock.sources.filter(s=>s.language===language)){
 const raw=readFileSync(new URL('../frequency lists/'+source.id,import.meta.url));
 assert.equal(raw.length,source.bytes);assert.equal(sha256(raw),source.sha256);
 let records=0;const data=JSON.parse(raw);
 for(const [rank,entry] of Object.entries(data)){
  assert.match(rank,/^\d+$/);const pairs=Object.entries(entry);assert.equal(pairs.length,1);
  const [[word,ipm]]=pairs;assert.ok(word.trim()&&typeof ipm==='number'&&Number.isFinite(ipm)&&ipm>=0);
  words.add(word.normalize('NFC'));records++;
 }
 assert.equal(records,source.records);sources.push({id:source.id,sha256:source.sha256,records});
}
const list=[...words].sort();words.clear();const file=join(dir,language+'.jsonl'),tmp=file+'.partial';
assert.ok(!existsSync(file)&&!existsSync(tmp));
writeFileSync(tmp,'',{flag:'wx'});
const counts=Object.fromEntries(queries.map(q=>[q.id,{exact:0,approximate:0,union:0}]));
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
 const pairs=new Map(queries.map(q=>[q.id,new Map()]));
 for(const s of states)for(const hit of run.results[s.id]){
  const m=pairs.get(s.query),bit=s.mode==='exact'?1:2;
  m.set(hit.word,(m.get(hit.word)??0)|bit);
 }
 let b='';
 for(const q of queries)for(const [word,mask] of [...pairs.get(q.id)].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0)){
  const c=counts[q.id];c.exact+=Number(!!(mask&1));c.approximate+=Number(!!(mask&2));c.union++;
  b+=JSON.stringify([q.id,word,mask])+'\n';
 }
 h.update(b);appendFileSync(tmp,b);
}
renameSync(tmp,file);
const receipt={schema:'stage55-source-only-capture/1',supplement:'cross-script exact proposals from frozen 4.4 table',normativeAcceptance:false,language,workloadSHA256:sha256(bytes),sourceReceipts:sources,words:list.length,states:states.length,counts,sha256:h.digest('hex'),fullChecks,oracleWords,oracleChecks,indexedOracleChecks,oraclePairs,oracleEquivalent:true,
 membershipClaims:0,openVocabularyExhausted:false,scope:'all approved Russian frequency spellings; frozen cross-script exact proposal channel only; no membership or correspondence claims',independentTestUsed:false};
writeFileSync(join(dir,language+'-receipt.json'),JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
writeFileSync(join(dir,language+'-performance.json'),JSON.stringify({totalMs:performance.now()-start,searchMs:performance.now()-started,maxRSSKiB:process.resourceUsage().maxRSS})+'\n',{flag:'wx'});
console.log(JSON.stringify({language,words:list.length,states:states.length,fullChecks,oracleWords,oracleChecks,indexedOracleChecks,oraclePairs,candidatePairs:Object.values(counts).reduce((n,r)=>n+r.union,0),sha256:receipt.sha256}));
