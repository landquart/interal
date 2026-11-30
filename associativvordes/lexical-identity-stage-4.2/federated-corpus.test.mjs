import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync,mkdtempSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {adaptMorphology,normalize,id,stable} from "./identity.mjs";
import {query,collectCandidates} from "./federated.mjs";
const corpus=process.argv[2];if(!corpus)throw Error("exact replay corpus required");
const rows=readFileSync(new URL("../evidence_graph/fixtures/records.ndjson",import.meta.url),"utf8").trim().split("\n").map(JSON.parse);
const root=mkdtempSync(join(tmpdir(),"stage42-federated-"));
try {
 // Small test-only morphology database containing real, previously locked importer fixture records.
 const path=join(root,"fixture.sqlite"),db=new DatabaseSync(path);
 db.exec("CREATE TABLE records(record_id TEXT PRIMARY KEY,raw TEXT);CREATE TABLE observations(observation_id TEXT PRIMARY KEY,record_id TEXT);CREATE TABLE lookup(language TEXT,key TEXT,observation_id TEXT);CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);");
 const putRecord=db.prepare("INSERT INTO records VALUES(?,?)"),putObs=db.prepare("INSERT INTO observations VALUES(?,?)"),putKey=db.prepare("INSERT INTO lookup VALUES(?,?,?)");
 const probes={};for(const r of rows){putRecord.run(r.id,stable(r));for(const o of adaptMorphology(r)){const oid=id("observation",o.source,o.resource,o.revision,o.language,o.recordId,o.role);putObs.run(oid,r.id);for(const k of normalize(o.language,o.lemma).keys)putKey.run(o.language,k,oid);(probes[o.language]??=[]).push(o.lemma)}}
 db.prepare("INSERT INTO metadata VALUES('receipt',?)").run(stable({partition:"fixture-only",recordsSHA256:"fixture-only",productionChanged:false,independentTest:false}));db.close();
 const cfg={sources:[{id:"etymology",kind:"corpus",path:corpus},{id:"morph-fixture",kind:"morphology",partition:"fixture-only",path},{id:"glemm-unavailable",kind:"glemm",unavailableReason:"not supplied to this CI job"}]};
 const output={};
 for(const language of ["en","de","fr","es","it","ru"]){
  const words=[...new Set(probes[language])].sort(),results=[];for(const word of words){
   const c=await collectCandidates(cfg,language,word);if(!c.observations.length)throw Error("no candidates");
   const q=await query(cfg,language,word);assert.equal(q.snapshot.heads.length,0);assert.ok(q.ranks.hybrid.every(r=>!r.establishesIdentity&&!r.establishesMembership));assert.ok(q.sourceStatus.some(s=>s.id==="glemm-unavailable"&&s.status==="unavailable"));
   results.push({word,etymology:c.sourceStatus.find(x=>x.id==="etymology").observations,morphology:c.sourceStatus.find(x=>x.id==="morph-fixture").observations,combined:c.observations.length});
  }
  output[language]={words:results.length,withBoth:results.filter(x=>x.etymology&&x.morphology).length,observations:results.reduce((n,r)=>n+r.combined,0)};
 }
 console.log(JSON.stringify({scope:"full pinned etymological corpus + finite real morphology fixtures; no semantic gold",byLanguage:output,independentTest:false,productionChanged:false}));
}finally{rmSync(root,{recursive:true,force:true})}
