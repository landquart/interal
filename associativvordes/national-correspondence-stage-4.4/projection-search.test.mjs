import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createProjectionSearch} from "./projection-search.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const data=json("search-projections.json"),graph=json("../historical-analysis-stage-4.3/reviewed-graph.json"),meta=json("documentary-annotations.json").familyMetadata;
const search=createProjectionSearch(data,graph,meta);
const q=(form,language,word)=>search({familyId:"et11:family:"+form,language,word});
test("documented historical stems bypass approximate search without granting permissions",()=>{
 for(const [form,word,stem] of [["ag","reaction","act"],["tag","tactile","tact"],["aud","auditor","audit"]]){
  const hits=q(form,"en",word).filter(x=>x.channel==="documented_historical_stem");
  assert.ok(hits.some(x=>x.form===stem&&x.projection.evidence.length));
  assert.ok(hits.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
 }
 assert.equal(q("ag","en","tactile").filter(x=>x.channel==="documented_historical_stem").length,1); // act occurs in tactile; only a candidate
});
test("cross-script candidates are exact projected keys, never proof or arbitrary edits",()=>{
 for(const [form,word] of [["son","сонорность"],["pan","панировка"],["sal","салат"],["voc","вокал"],["regul","регуляция"]]){
  const hits=q(form,"ru",word).filter(x=>x.channel==="cross_script_key");
  assert.ok(hits.length&&hits.every(x=>!x.establishesCorrespondence&&!x.establishesMembership));
 }
 assert.equal(q("son","ru","сн").length,0);
 assert.equal(q("son","en","сонорный").length,0);
 assert.ok(q("son","ru","сон").some(x=>x.channel==="cross_script_key")); // homonym is deliberately just a candidate
});
test("unreviewed or out-of-scope historical projections fail closed",()=>{
 const copy=structuredClone(data);copy.historical[0].familyId="et11:family:ag";
 assert.throws(()=>createProjectionSearch(copy,graph,meta));
 const missing=structuredClone(data);missing.historical[0].evidence=["missing"];
 assert.throws(()=>createProjectionSearch(missing,graph,meta));
});
