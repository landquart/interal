import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {verifyGitBlob,sha256} from "../lexical-identity-stage-4.2/persistence.mjs";
import {completeRegistry} from "./complete-registry.mjs";
const read=n=>readFileSync(new URL(n,import.meta.url));
const json=n=>JSON.parse(read(n));
const reviewedBridges=[
 {anchor:"en-son-offspring",development:"et32:case:001",senseKey:"son:noun:child",decision:"en-son-offspring:54518:sense:0",
  rationale:"Both editorial readings explicitly denote a parent's male child."},
 {anchor:"es-salir-exit",development:"et32:case:036",senseKey:"salir:verb:exit",decision:"es-salir-exit:119431:sense:0",
  rationale:"Both readings denote leaving an interior; neither is restricted to vehicles or the rising sun."},
 {anchor:"fr-son-possession",development:"et32:case:029",senseKey:"son:possessive:suus",decision:"fr-son-possession:54529:sense:0",
  rationale:"Third-person possessive determiner with his/her interpretation; material and sound nouns excluded."},
 {anchor:"it-civile-civic",development:"et32:case:086",senseKey:"civile:adj:citizen",decision:"it-civile-civic:2604804:sense:0",
  rationale:"Both readings explicitly concern citizens; nonmilitary, cultural and manners readings are separate."}
];
const key=(r)=>stable([r.elementId,r.language,r.lexemeId,r.senseId,r.nationalForm]);
const unsupported=reason=>({status:"unsupported",reason,establishesMembership:false});
export function archivedBridge(){
 const {unified,report}=completeRegistry();
 const reviewBytes=read("../lexical-identity-stage-4.2/manual-cross-source-review.json");
 const receiptBytes=read("../../audit/associative-index-stage-4.2/manual-cross-source-receipt.json");
 verifyGitBlob(reviewBytes,"e9859dd464a7816359aa0c4dd60e252a9e3007f5");
 verifyGitBlob(receiptBytes,"8a0665e466aecac4fed7b6d6a5bc37468c74031d");
 const review=JSON.parse(reviewBytes),receipt=JSON.parse(receiptBytes);
 assert.equal(sha256(reviewBytes),receipt.reviewSHA256);
 assert.equal(receipt.archiveSHA256,json("../lexical-identity-stage-4.2/corpus-lock.json").wiktextract.files["raw-wiktextract-data.jsonl.gz"].sha256);
 assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
 const devBytes=read("../experimental-stage-3.2/reviewed-cases.json");
 verifyGitBlob(devBytes,receipt.developmentGitBlobSHA1);
 const dev=new Map(JSON.parse(devBytes).rows.filter(r=>r.role==="development_diagnostic").map(r=>[r.id,r]));
 const original=new Map(review.cases.map(r=>[r.id,r]));
 const byId=new Map(reviewedBridges.map(r=>[r.anchor,r]));
 const groups=Object.values(report.registry).flat(),aliases=new Map(),diagnostics=[];
 for(const a of receipt.rows){
  const source=original.get(a.id),d=dev.get(a.development);
  assert.ok(source&&d&&source.development===d.id&&source.language===d.language&&source.lemma===d.lemma);
  const target=groups.filter(g=>g.decisions.some(r=>r.id===d.id));
  assert.equal(target.length,1);
  const group=target[0],bridge=byId.get(a.id);
  if(bridge)assert.equal(bridge.senseKey,d.sense_key);
  for(const entry of a.cases){
   const raw=source.entries.find(e=>e.line===entry.line);
   assert.ok(raw&&/^[a-f0-9]{64}$/.test(entry.rawSHA256));
   assert.equal(entry.lexeme.expected,raw.lexeme);assert.equal(entry.lexeme.after,raw.lexeme);
   assert.equal(entry.senses.length,raw.senses.length);
   for(const [i,s] of entry.senses.entries()){
    assert.equal(s.expected,raw.senses[i][0]);assert.equal(s.after,raw.senses[i][0]);
    const exact=Boolean(bridge&&bridge.decision===s.decisionId&&entry.lexeme.after==="same"&&s.after==="same");
    const external={elementId:group.elementId,language:group.language,nationalForm:group.nationalForm,
       lexemeId:entry.lexeme.b,senseId:s.b};
    const diagnostic={anchor:a.id,development:d.id,lemma:group.lemma,source:external,
      sourceLine:entry.line,rawSHA256:entry.rawSHA256,archiveSHA256:receipt.archiveSHA256,
      lexicalDecisionId:entry.lexeme.decisionId,senseDecisionId:s.decisionId,
      priorIdentity:s.after,scopeStatus:exact?"reviewed_exact_reading":s.after==="same"?"scope_not_established":"identity_not_confirmed",
      ...(exact?{target:{elementId:group.elementId,language:group.language,nationalForm:group.nationalForm,
        lexemeId:group.lexemeId,senseId:group.senseId},rationale:bridge.rationale}:{})};
    diagnostics.push(diagnostic);
    if(exact){assert.ok(!aliases.has(key(external)));aliases.set(key(external),diagnostic);}
   }
  }
 }
 assert.equal(aliases.size,reviewedBridges.length);
 function lookup(query){
  const alias=aliases.get(key(query));
  if(!alias)return unsupported("archived_reading_scope_unconfirmed");
  if(query.lemma!==undefined&&query.lemma!==alias.lemma)return unsupported("archived_lemma_mismatch");
  const result=unified.lookup({...alias.target,lemma:alias.lemma,...(Object.hasOwn(query,"span")?{span:query.span}:{})});
  if(result.status==="unsupported")return result;
  return {...result,archivedIdentity:structuredClone(alias),establishesMembership:false};
 }
 const summary={schema:"interal-stage44-archived-cross-source-bridge/1",
   scope:"previously verified stage 4.2 archive receipt; no new raw Wiktextract replay",
   sourceReceiptSHA256:sha256(receiptBytes),reviewSHA256:receipt.reviewSHA256,archiveSHA256:receipt.archiveSHA256,
   records:diagnostics.length,reviewedExactScopes:aliases.size,
   scopeNotEstablished:diagnostics.filter(d=>d.scopeStatus==="scope_not_established").length,
   identityNotConfirmed:diagnostics.filter(d=>d.scopeStatus==="identity_not_confirmed").length,
   canonicalHeadsCreated:0,productionChanged:false,independentTestUsed:false,diagnostics};
 return {lookup,summary,unified};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const {summary}=archivedBridge(),content=JSON.stringify(summary,null,2)+"\n";
 if(process.argv[2])writeFileSync(process.argv[2],content,{flag:"wx"});
 const {diagnostics,...rest}=summary;
 console.log("archived bridge "+JSON.stringify({...rest,reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
