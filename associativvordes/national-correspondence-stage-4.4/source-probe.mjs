import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {collectCandidates} from "../lexical-identity-stage-4.2/federated.mjs";
import {build,normalize,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {etymdbClaim,wikiClaims,vasmerClaims,morphologyClaims,mergeClaims,bindReviewedEtymDB} from "../historical-analysis-stage-4.3/claims.mjs";
import {compileGraph,digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {replayUnified} from "./unified-registry.mjs";

const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const config=JSON.parse(readFileSync(process.argv[2],"utf8"));
const {unified,report}=replayUnified();
const corpusLock=json("../lexical-identity-stage-4.2/corpus-lock.json");
const base=json("../historical-analysis-stage-4.3/reviewed-graph.json");
const bindingRows=json("../historical-analysis-stage-4.3/source-bindings.json");
const groups=new Map(),locators=new Map(),cases=[];
const remember=g=>{groups.set(g.evidence.id,g);if(g.evidence.source==="EtymDB")locators.set(g.evidence.locator.line,g);return g.claims.map(x=>x.id)};
for(const r of unified.expanded.records){
  const collected=await collectCandidates(config,r.language,r.lemma);
  const registry=build(collected.observations);
  const snap=registry.snapshot(),recordById=new Map(snap.records.map(x=>[x.id,x]));
  const lexById=new Map(snap.lexemes.map(x=>[x.id,x])),lemmaById=new Map(snap.lemmas.map(x=>[x.id,x]));
  const candidates=snap.observations.map(x=>{
    const entry=recordById.get(x.recordId),lex=lexById.get(x.lexemeId),lemma=lemmaById.get(x.lemmaId);
    return {observationId:x.id,lexemeId:x.lexemeId,senseIds:x.senseIds,source:entry.source,revision:entry.revision,
      nativeId:lex?.nativeKey??null,locator:entry.locator,lemma:lemma?.canonical??null,
      exactCanonical:lemma?.canonical===normalize(r.language,r.lemma).canonical,status:"unreviewed_identity"};
  });
  const claimIds=new Set();
  for(const obs of collected.observations){
    let g=null;
    if(obs.source==="Wiktextract")g=wikiClaims(obs);
    else if(obs.source==="Vasmer")g=vasmerClaims(obs);
    else if(["MorphyNet","UDer","GLeMM"].includes(obs.source))g=morphologyClaims(obs.raw);
    if(g)for(const id of remember(g))claimIds.add(id);
  }
  for(const group of collected.relations.values())for(const raw of group){
    for(const id of remember(etymdbClaim(raw,corpusLock.etymdb.revision)))claimIds.add(id);
  }
  cases.push({id:r.id,language:r.language,lemma:r.lemma,reviewIdentity:r.identity,
    candidateObservations:candidates,sourceClaimIds:[...claimIds].sort(),
    sourceStatus:collected.sourceStatus.map(s=>({id:s.id,status:s.status,observations:s.observations??null,
      reason:s.reason??null,receipt:s.receipt?{version:s.receipt.version??null,
        logicalSHA256:s.receipt.logicalObservationSHA256??s.receipt.logicalProjectionSHA256??null,
        coverage:s.receipt.sources??null}:null})),
    automaticallyConfirmed:0,establishesMembership:false});
}
const bundle=mergeClaims([...groups.values()]);
assert.ok(bundle.claims.every(c=>c.establishesPath===false));
const verifiedHistoricalBindings=[];
for(const b of bindingRows){
  const g=locators.get(b.physicalLine);
  if(!g){verifiedHistoricalBindings.push({id:b.id,status:"unavailable_in_retrieved_sources"});continue}
  const doc=base.evidence.find(x=>x.id===b.documentary);
  const edge=bindReviewedEtymDB(g,b,doc);
  const graph=compileGraph({...base,evidence:[...base.evidence,g.evidence],edges:[...base.edges,edge]});
  assert.ok(graph.paths({from:edge.from,to:edge.to}).paths.some(x=>x.steps.includes(edge.id)));
  verifiedHistoricalBindings.push({id:b.id,status:"verified_historical_edge",nativeEndpoints:edge.nativeEndpoints,
    evidenceId:g.evidence.id,locator:g.evidence.locator,sourceSHA256:g.evidence.sha256});
}
const byLanguage=Object.fromEntries(["en","de","fr","es","it","ru"].map(lang=>{
  const rows=cases.filter(x=>x.language===lang);
  return [lang,{cases:rows.length,withCandidates:rows.filter(x=>x.candidateObservations.length).length,
    withSourceClaims:rows.filter(x=>x.sourceClaimIds.length).length,observations:rows.reduce((s,x)=>s+x.candidateObservations.length,0)}];
}));
const inventories=new Map();
for(const c of cases)for(const s of c.sourceStatus)if(s.status!=="not_applicable")inventories.set(s.id,s);
const inventory=[...inventories.values()].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0).map(({observations,...s})=>s);
const bySource={};
for(const e of bundle.evidence)(bySource[e.source]??={records:0,claims:0}).records++;
const evidenceById=new Map(bundle.evidence.map(x=>[x.id,x]));
for(const c of bundle.claims)bySource[evidenceById.get(c.evidence).source].claims++;
const output={schema:"interal-stage44-source-probe/1",scope:"all permitted 93 development cases; raw-source retrieval, not adjudicated identity",
  summary:{cases:cases.length,withCandidates:cases.filter(x=>x.candidateObservations.length).length,
    withSourceClaims:cases.filter(x=>x.sourceClaimIds.length).length,observations:cases.reduce((s,x)=>s+x.candidateObservations.length,0),
    uniqueEvidence:bundle.evidence.length,uniqueClaims:bundle.claims.length,automaticallyPromoted:0,
    reviewedHistoricalBindings:verifiedHistoricalBindings.filter(x=>x.status==="verified_historical_edge").length},
  byLanguage,bySource,inventory,verifiedHistoricalBindings,sourceClaimDigest:digest(bundle),
  cases,sourceEvidence:bundle.evidence.map(({raw,...e})=>e),claims:bundle.claims,productionChanged:false,independentTestUsed:false};
const content=JSON.stringify(output,null,2)+"\n";
writeFileSync(process.argv[3],content,{flag:"wx"});
const {cases:_,sourceEvidence:__,claims:___,...summary}=output;
console.log("source replay "+JSON.stringify({...summary,reportSHA256:createHash("sha256").update(content).digest("hex")}));
