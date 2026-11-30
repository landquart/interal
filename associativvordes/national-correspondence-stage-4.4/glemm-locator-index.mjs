import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
const stable=x=>JSON.stringify(x,(_k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const digest=x=>sha(stable(x));
const key=(lang,lemma)=>stable([lang,lemma.normalize('NFC')]);
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
export function createGlemmLocatorIndex(receipt,queryBytes,locatorBytes){
 assert.equal(receipt.schema,'interal-stage44-glemm-local-recovery-receipt/1');
 assert.equal(receipt.sourceRevision,'395020177a96a81177582fb59664509ff015f934');
 assert.equal(receipt.archiveSHA256,'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40');
 assert.equal(receipt.automaticallyPromoted,0);
 assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
 assert.equal(sha(queryBytes),receipt.querySHA256);assert.equal(sha(locatorBytes),receipt.fullLocatorFileSHA256);
 const queries=JSON.parse(queryBytes),locators=JSON.parse(locatorBytes),artifacts=new Map(receipt.artifacts.map(a=>[a.artifact,a])),summaries=new Map(receipt.caseSummaries.map(c=>[c.id,c]));
 assert.equal(artifacts.size,12);assert.equal(receipt.verifiedFiles,12);assert.equal(receipt.physicalRows,2802615);
 assert.equal([...artifacts.values()].reduce((s,a)=>s+a.records,0),receipt.physicalRows);
 assert.equal(queries.length,receipt.cases);assert.equal(summaries.size,queries.length);assert.equal(Object.keys(locators).length,queries.length);
 const records=new Map(),byWord=new Map(),ids=new Set();let covered=0;
 for(const [id,language,lemma] of queries){
  assert.ok(!ids.has(id));ids.add(id);const summary=summaries.get(id),rows=locators[id];
  assert.ok(summary&&summary.language===language&&summary.lemma===lemma&&Array.isArray(rows));
  assert.equal(summary.candidateRecords,rows.length);assert.equal(summary.establishesCorrespondence,false);assert.equal(summary.establishesMembership,false);
  covered+=Number(rows.length>0);const word=key(language,lemma),matches=byWord.get(word)??new Map(),seen=new Set();
  for(const [artifact,line,rowSHA,evidenceId] of rows){
   const a=artifacts.get(artifact);assert.ok(a&&a.language===language&&hex(a.sha256)&&hex(rowSHA));
   assert.ok(Number.isSafeInteger(line)&&line>=2&&line<=a.records+1);
   assert.equal(evidenceId,'evidence:'+digest([artifact,receipt.sourceRevision,a.sha256,null,line,rowSHA,'isolated-morphology-import/1.0.2']));
   assert.ok(!seen.has(evidenceId));seen.add(evidenceId);
   const loc={channel:'glemm_morphology',source:'GLeMM',revision:receipt.sourceRevision,evidenceId,artifact,artifactSHA256:a.sha256,line,rowSHA256:rowSHA,establishesCorrespondence:false,establishesMembership:false};
   if(records.has(evidenceId))assert.deepEqual(records.get(evidenceId),loc);
   records.set(evidenceId,loc);matches.set(evidenceId,loc);
  }
  byWord.set(word,matches);
 }
 assert.equal(covered,receipt.casesWithCandidates);assert.equal(records.size,receipt.selectedRecords);
 for(const a of artifacts.values())assert.equal([...records.values()].filter(r=>r.artifact===a.artifact).length,a.selected);
 return {lookup({language,lemma}){const word=key(language,lemma),matches=byWord.get(word);return {status:matches?'verified_projection':'not_projected',exhaustiveForProjection:!!matches,exhaustiveForCorrespondence:false,candidates:structuredClone(matches?[...matches.values()]:[])};},summary:{queries:queries.length,covered,distinctWords:byWord.size,records:records.size,automaticallyPromoted:0}};
}
