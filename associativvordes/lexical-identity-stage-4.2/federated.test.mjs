import assert from "node:assert/strict";
import {mkdtempSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {adaptMorphology,build,stable} from "./identity.mjs";
import {candidateView,observationUnion,collectCandidates} from "./federated.mjs";
import {openLedger} from "./review-ledger.mjs";
const source=new URL("../evidence_graph/fixtures/records.ndjson",import.meta.url);
const actual=readFileSync(source,"utf8").trim().split("\n").map(JSON.parse).flatMap(adaptMorphology);
for(const language of ["en","de","fr","es","it","ru"]){
 const obs=actual.filter(x=>x.language===language);assert.ok(obs.length);
 const word=obs[0].lemma;
 const q=candidateView({observations:observationUnion([obs,obs]),sourceStatus:[{id:"fixture",status:"queried"}]},language,word);
 assert.equal(q.snapshot.observations.length,build(obs).snapshot().observations.length);
 assert.ok(q.ranks.hybrid.length);
 assert.ok(q.ranks.hybrid.every(r=>!r.establishesIdentity&&!r.establishesMembership));
 assert.deepEqual(q,candidateView({observations:observationUnion([[...obs].reverse()]),sourceStatus:[{id:"fixture",status:"queried"}]},language,word));
}
assert.throws(()=>observationUnion([[actual[0]],[{...actual[0],lemma:"different"}]]),/conflicting observation/);
const missing=await collectCandidates({sources:[{id:"wiktextract",kind:"corpus",unavailableReason:"fixture unavailable"}]},"en","bank");
assert.equal(missing.sourceStatus[0].status,"unavailable");
assert.equal(missing.observations.length,0);
const root=mkdtempSync(join(tmpdir(),"stage42-ledger-"));const path=join(root,"review.sqlite");
const fixture=(recordId)=>({recordId,role:"entry",source:"fixture",resource:"fixture",revision:"1",language:"en",original:"bank",lemma:"bank",pos:"NOUN",definition:"synthetic",nativeSenseKey:"s",raw:{recordId},locator:recordId});
const obs=[fixture("a"),fixture("b")],s=build(obs).snapshot(),[a,b]=s.observations;
const decision={id:"fixture-review",type:"same_lexeme",a:a.lexemeId,b:b.lexemeId,reviewer:"fixture-only",rationale:"synthetic review contract",evidenceIds:[a.evidenceId,b.evidenceId]};
try{
 let l=openLedger(path);const v1=l.append({observations:obs},null);assert.equal(v1.seq,1);
 assert.throws(()=>l.append({decisions:[decision]},null),/stale ledger/);
 const v2=l.append({decisions:[decision]},v1.hash);assert.equal(v2.seq,2);
 assert.equal(l.snapshot(1).registry.compareLexemes(a.lexemeId,b.lexemeId).status,"unresolved");
 assert.equal(l.snapshot().registry.compareLexemes(a.lexemeId,b.lexemeId).status,"same");
 assert.deepEqual(l.append({decisions:[decision]},v2.hash),v2);
 assert.throws(()=>l.append({decisions:[{...decision,rationale:"changed"}]},v2.hash),/immutable/);
 assert.deepEqual(l.verify(),v2);l.close();
 l=openLedger(path);assert.deepEqual(l.head(),v2);assert.equal(l.snapshot().inputs.decisions.length,1);
 assert.throws(()=>l.append({decisions:[{...decision,id:"invalid",a:"missing"}]},v2.hash),/unknown lexemes/);assert.deepEqual(l.head(),v2);l.close();
}finally{rmSync(root,{recursive:true,force:true})}
console.log("federation (six real-source fixture languages) and durable review ledger: passed");
