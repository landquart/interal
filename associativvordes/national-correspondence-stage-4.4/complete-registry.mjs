import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,renameSync,unlinkSync,existsSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {replayUnified} from "./unified-registry.mjs";
import {replayFresh} from "./fresh-development.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";

export function completeRegistry(){
  const {data,report:fresh}=replayFresh();
  const prior=replayUnified();
  const {unified,report}=replayUnified({documentaryInputs:[data]});
  const all=Object.values(report.registry).flat();
  assert.equal(report.sourceDecisions,prior.report.sourceDecisions+fresh.total);
  assert.equal(report.identityObservations,prior.report.identityObservations+fresh.total);
  assert.equal(all.length,Object.values(prior.report.counts).reduce((a,b)=>a+b,0)+fresh.total);
  assert.ok(all.every(x=>x.establishesMembership===false));
  for(const old of Object.values(prior.report.registry).flat()){
    assert.deepEqual(unified.lookup(old),old,"Prior exact-scope decision changed");
  }
  for(const r of fresh.records){
    const found=unified.lookup(r);
    assert.equal(found.status,r.status);
    assert.equal(found.senseId,r.senseId);
    assert.equal(found.decisions.length,1);
    assert.equal(found.decisions[0].id,r.id);
  }
  const output={...report,schema:"interal-stage44-complete-registry/1",scope:"complete reviewed development register; no production membership writes",
    freshInputFingerprint:fresh.inputFingerprint,freshRegistryFingerprint:fresh.registryFingerprint,
    previousDecisionCount:prior.report.sourceDecisions,previousRegistryFingerprint:digest(prior.report.registry),
    sourceRegistryFingerprint:digest(report.registry)};
  return {unified,report:output};
}
export function writeAtomic(path,report){
  if(existsSync(path))throw Error("Immutable registry output already exists");
  const content=JSON.stringify(report,null,2)+"\n";
  const temp=path+"."+process.pid+".partial";
  try{writeFileSync(temp,content,{flag:"wx"});renameSync(temp,path)}finally{if(existsSync(temp))unlinkSync(temp)}
  return createHash("sha256").update(content).digest("hex");
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  const {report}=completeRegistry();
  const reportSHA256=process.argv[2]?writeAtomic(process.argv[2],report):createHash("sha256").update(JSON.stringify(report,null,2)+"\n").digest("hex");
  const {registry,...summary}=report;
  console.log("complete registry "+JSON.stringify({...summary,reportSHA256}));
}
