import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {adaptMorphology,build,normalize,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {morphologyClaims,mergeClaims} from "../historical-analysis-stage-4.3/claims.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {developmentInput} from "./expanded-development.mjs";

const hash=b=>createHash("sha256").update(b).digest("hex");
const bytes=readFileSync(process.argv[2]),receipt=JSON.parse(readFileSync(process.argv[3],"utf8"));
assert.equal(hash(bytes),receipt.projectedSHA256);
const devBytes=readFileSync(new URL("../experimental-stage-3.2/reviewed-cases.json",import.meta.url));
const devGitBlob=createHash("sha1").update("blob "+devBytes.length+"\0").update(devBytes).digest("hex");
assert.equal(devGitBlob,receipt.developmentGitBlob);
const dev=developmentInput(JSON.parse(devBytes));
const rows=bytes.length?bytes.toString("utf8").trimEnd().split("\n").map(JSON.parse):[];
assert.equal(rows.length,receipt.inputs.reduce((n,r)=>n+r.selected,0));
const physical=new Set();
for(const row of rows){
  assert.ok(!physical.has(row.id),"duplicate locked source record");
  physical.add(row.id);
  assert.equal(row.body.review_status,"unreviewed");
  assert.equal(row.body.establishes_membership,false);
}
const bundle=mergeClaims(rows.map(morphologyClaims));
assert.ok(bundle.claims.every(c=>c.establishesPath===false));
const observations=rows.flatMap(adaptMorphology);
const registry=build(observations),snapshot=registry.snapshot();
const records=new Map(snapshot.records.map(x=>[x.id,x]));
const lexemes=new Map(snapshot.lexemes.map(x=>[x.id,x]));
const lemmas=new Map(snapshot.lemmas.map(x=>[x.id,x]));
const byWord=new Map();
for(const obs of snapshot.observations){
  const rec=records.get(obs.recordId),lex=lexemes.get(obs.lexemeId),lemma=lemmas.get(obs.lemmaId);
  if(!lemma||!lex)continue;
  const key=stable([lex.language,normalize(lex.language,lemma.canonical).canonical]);
  if(!byWord.has(key))byWord.set(key,[]);
  byWord.get(key).push({observationId:obs.id,lexemeId:obs.lexemeId,senseIds:obs.senseIds,source:rec.source,
    locator:rec.locator,sourceRecordId:rec.originalId,status:"unreviewed_identity"});
}
const byLanguage={};
const cases=dev.rows.map(r=>{
  const candidates=byWord.get(stable([r.language,normalize(r.language,r.lemma).canonical]))??[];
  const x=byLanguage[r.language]??={cases:0,withCandidates:0,candidateObservations:0};
  x.cases++;x.withCandidates+=Number(candidates.length>0);x.candidateObservations+=candidates.length;
  return {id:r.id,language:r.language,lemma:r.lemma,candidates,establishesCorrespondence:false,establishesMembership:false};
});
const out={schema:"interal-stage44-morphology-replay/1",scope:"locked MorphyNet and UDer development projection",
  sourceProjectionSHA256:hash(bytes),sourceReceipt:receipt,identityFingerprint:digest(snapshot),
  sourceClaimDigest:digest(bundle),summary:{cases:cases.length,withCandidates:cases.filter(c=>c.candidates.length).length,
    uniqueEvidence:bundle.evidence.length,uniqueClaims:bundle.claims.length,observations:observations.length,
    automaticallyPromoted:0},byLanguage,cases,productionChanged:false,independentTestUsed:false};
const content=JSON.stringify(out,null,2)+"\n";
writeFileSync(process.argv[4],content,{flag:"wx"});
console.log("morphology replay "+JSON.stringify({summary:out.summary,byLanguage,sourceProjectionSHA256:out.sourceProjectionSHA256,
  sourceClaimDigest:out.sourceClaimDigest,reportSHA256:hash(content)}));
