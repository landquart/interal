import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {stable,id,normalize} from "../lexical-identity-stage-4.2/identity.mjs";
const sha=b=>createHash("sha256").update(b).digest("hex");
const hex=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const key=(language,lemma)=>stable([language,normalize(language,lemma).exact]);
const scope=r=>stable([r.elementId,r.language,r.lexemeId,r.senseId,r.nationalForm]);
const unsupported=reason=>({status:"unsupported",reason,establishesMembership:false});
const pin="98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da";
const revision="provided snapshot, date unknown";
const sourceLexeme=(language,line)=>id("lexeme","Wiktextract",pin,revision,language,String(line),"article");
export function validateRecoveryReceipt(receipt,prior,review){
 assert.equal(receipt.schema,"interal-stage44-wiktextract-ru-recovery-receipt/1");
 assert.equal(receipt.archiveSHA256,pin);assert.equal(receipt.bytes,285783049);
 assert.equal(receipt.physicalRows,2737018);assert.equal(receipt.definitionLanguage,"ru");
 assert.equal(receipt.revision,revision);assert.equal(prior.archiveSHA256,pin);
 assert.equal(receipt.automaticallyPromoted,0);assert.equal(receipt.productionChanged,false);
 assert.equal(receipt.independentTestUsed,false);assert.equal(receipt.archivedUniqueRowsReverified,12);
 const expected=new Map();
 for(const a of prior.rows)for(const c of a.cases){
  const value={line:c.line,rawSHA256:c.rawSHA256,lexemeId:c.lexeme.b,senseIds:c.senses.map(s=>s.b)};
  if(expected.has(c.line))assert.deepEqual(expected.get(c.line),value);
  expected.set(c.line,value);
 }
 assert.equal(expected.size,12);
 assert.deepEqual(receipt.archivedRows,[...expected.values()].sort((a,b)=>a.line-b.line));
 assert.equal([...expected.values()].reduce((n,r)=>n+r.senseIds.length,0),receipt.archivedReviewSenseSlots);
 assert.equal(review.schema,"interal-stage44-wiktextract-ru-reading-review/1");
 assert.equal(review.archiveSHA256,pin);assert.equal(review.projectionSHA256,receipt.reportSHA256);
 assert.equal(review.canonicalHeadsCreated,0);assert.equal(review.productionChanged,false);assert.equal(review.independentTestUsed,false);
 assert.equal(new Set(review.rows.map(r=>r.decisionId)).size,review.rows.length);
 for(const r of review.rows){
  assert.ok(Number.isSafeInteger(r.line)&&r.line>0&&r.line<=receipt.physicalRows&&Number.isSafeInteger(r.slot)&&r.slot>=0&&hex(r.rawSHA256));
  assert.ok(r.lemma&&r.pos&&r.rationale&&Array.isArray(r.definition)&&r.definition.length);
  assert.equal(r.establishesMembership,false);
 }
 return true;
}
export function createWiktextractSourceIndex(receipt,queriesBytes,projectionBytes,prior,review){
 validateRecoveryReceipt(receipt,prior,review);
 assert.equal(sha(queriesBytes),receipt.querySHA256);assert.equal(sha(projectionBytes),receipt.reportSHA256);
 assert.equal(projectionBytes.length,receipt.reportBytes);
 const p=JSON.parse(projectionBytes),queries=JSON.parse(queriesBytes);
 assert.equal(p.schema,"interal-stage44-wiktextract-ru-replay/1");
 for(const k of ["archiveSHA256","bytes","revision","definitionLanguage","uncompressedSHA256","physicalRows","controlRecords","controlSenseSlots","controlRecordsWithEtymology","otherOrRedirect","cases","casesWithCandidates","developmentCasesWithCandidates","originalControlsWithCandidates","selectedRecords","selectedSenseSlots","selectedLexicalSenses","selectedRecordsWithEtymology","querySHA256","automaticallyPromoted","productionChanged","independentTestUsed"])assert.equal(stable(p[k]),stable(receipt[k]),k);
 const byLine=new Map(),byWord=new Map();
 for(const r of p.locators){
  assert.ok(Number.isSafeInteger(r.line)&&r.line>0&&r.line<=p.physicalRows&&!byLine.has(r.line)&&hex(r.rawSHA256));
  assert.equal(r.establishesCorrespondence,false);assert.equal(r.establishesMembership,false);
  assert.ok(Object.hasOwn(p.controlRecords,r.language)&&r.lemma);
  if(r.formOnly){assert.equal(r.lexemeId,null);assert.equal(r.senses.length,0)}
  else assert.equal(r.lexemeId,sourceLexeme(r.language,r.line));
  const counts=new Map();
  for(const s of r.senses){const k=stable(s.nativeKey);counts.set(k,(counts.get(k)??0)+1)}
  const ids=new Set(),slots=new Set();
  for(const s of r.senses){
   assert.ok(Number.isSafeInteger(s.slot)&&s.slot>=0&&s.slot<r.sourceSenseSlots&&!slots.has(s.slot));
   const expected=counts.get(stable(s.nativeKey))===1?id("sense",r.lexemeId,s.nativeKey):id("sense",r.lexemeId,s.nativeKey,"sense:"+s.slot);
   assert.equal(s.senseId,expected);assert.ok(!ids.has(expected));ids.add(expected);slots.add(s.slot);
  }
  byLine.set(r.line,r);const k=key(r.language,r.lemma),list=byWord.get(k)??[];
  list.push(r);byWord.set(k,list);
 }
 assert.equal(byLine.size,p.selectedRecords);
 assert.equal([...byLine.values()].reduce((n,r)=>n+r.sourceSenseSlots,0),p.selectedSenseSlots);
 assert.equal([...byLine.values()].reduce((n,r)=>n+r.senses.length,0),p.selectedLexicalSenses);
 assert.equal([...byLine.values()].filter(r=>r.hasEtymology).length,p.selectedRecordsWithEtymology);
 assert.equal(queries.length,p.cases);assert.equal(p.caseResults.length,p.cases);
 let covered=0;const queried=new Set();
 for(const [i,[caseId,language,lemma]] of queries.entries()){
  const k=key(language,lemma),expected=(byWord.get(k)??[]).map(r=>r.line);queried.add(k);
  assert.deepEqual(p.caseResults[i],{id:caseId,language,lemma,lines:expected});
  covered+=Number(expected.length>0);
 }
 assert.equal(covered,p.casesWithCandidates);assert.ok([...byWord.keys()].every(k=>queried.has(k)));
 for(const a of receipt.archivedRows){
  const r=byLine.get(a.line);assert.ok(r);assert.equal(r.rawSHA256,a.rawSHA256);
  assert.equal(r.lexemeId,a.lexemeId);assert.deepEqual(r.senses.map(s=>s.senseId),a.senseIds);
 }
 for(const a of review.rows){
  const r=byLine.get(a.line);assert.ok(r);assert.equal(r.rawSHA256,a.rawSHA256);
  assert.deepEqual([r.language,r.lemma,r.pos],[a.language,a.lemma,a.pos]);
  const s=r.senses.find(s=>s.slot===a.slot);assert.ok(s);assert.deepEqual(s.definition,a.definition);
  assert.equal(s.senseId,id("sense",r.lexemeId,"sense:"+a.slot));
 }
 return {lookup({language,lemma}){
  const k=key(language,lemma);
  return {status:queried.has(k)?"verified_projection":"not_projected",exhaustiveForProjection:queried.has(k),
   exhaustiveForCorrespondence:false,candidates:structuredClone(byWord.get(k)??[])};
 },summary:{queries:p.cases,covered:p.casesWithCandidates,records:p.selectedRecords,senses:p.selectedLexicalSenses,
 archivedRows:receipt.archivedUniqueRowsReverified,reviewedReadings:review.rows.length,automaticallyPromoted:0}};
}
// Crosswalks use exact source reading IDs, not matching word strings. The
// independently recorded source reading review preserves the original
// correspondence status. Neither the review nor the source claims add heads.
export function createRecoveredReadingBridge(unified,registryReport,receipt,prior,review){
 validateRecoveryReceipt(receipt,prior,review);
 const groups=Object.values(registryReport.registry).flat(),aliases=new Map();
 for(const a of review.rows){
  const matches=groups.filter(g=>g.decisions.some(d=>d.id===a.decisionId));assert.equal(matches.length,1,a.decisionId);
  const g=matches[0];assert.deepEqual([g.language,g.lemma],[a.language,a.lemma]);
  const lexemeId=sourceLexeme(a.language,a.line),senseId=id("sense",lexemeId,"sense:"+a.slot);
  const source={elementId:g.elementId,language:g.language,lexemeId,senseId,nationalForm:g.nationalForm};
  const target={elementId:g.elementId,language:g.language,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm};
  const k=scope(source);assert.ok(!aliases.has(k));
  aliases.set(k,{source,target,lemma:g.lemma,review:a,archiveSHA256:pin});
 }
 return {lookup(query){
  const a=aliases.get(scope(query));if(!a)return unsupported("recovered_reading_scope_unconfirmed");
  if(query.lemma!==undefined&&query.lemma!==a.lemma)return unsupported("recovered_reading_lemma_mismatch");
  const result=unified.lookup({...a.target,lemma:a.lemma,...(Object.hasOwn(query,"span")?{span:query.span}:{})});
  if(result.status==="unsupported")return result;
  return {...result,recoveredIdentity:structuredClone(a),establishesMembership:false};
 },summary:{reviewedExactScopes:aliases.size,canonicalHeadsCreated:0,productionChanged:false,independentTestUsed:false},
 reviewedScopes:()=>structuredClone([...aliases.values()])};
}
