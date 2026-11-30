import test from "node:test";
import assert from "node:assert/strict";
import {discoverNative} from "./native-discovery.mjs";
const nodes={a:{id:"a",language:"la",form:"fixture"},b:{id:"b",language:"en",form:"fixture-b"},
 c:{id:"c",language:"de",form:"fixture-c"},d:{id:"d",language:"fr",form:"fixture-d"}};
const rows={a:[{line:1,kind:"bor",child:"b",parents:["a"]},{line:2,kind:"cog",child:"d",parents:["a"]}],
 b:[{line:3,kind:"der",child:"c",parents:["b"]}],c:[{line:4,kind:"der(s)",child:"b",parents:["c"]}]};
const reader={fingerprint:"synthetic-contract-only",node:id=>nodes[id],outgoing:id=>rows[id]??[]};
test("native search keeps ambiguous ancestry, cycles and cognacy separate",()=>{
 const r=discoverNative(reader,"a");
 assert.deepEqual(r.candidates.map(n=>n.id),["b","c"]);
 assert.equal(r.edges.length,4);assert.equal(r.processed,3);assert.equal(r.exhaustive,true);
 assert.equal(r.edges.find(e=>e.line===2).channel,"nontraversable");
 assert.equal(r.edges.find(e=>e.line===3).channel,"ambiguous_candidate");
 assert.ok(r.edges.every(e=>!e.establishesPath));
 assert.ok(r.candidates.every(e=>!e.establishesCorrespondence));
});
test("budgeted search resumes from a verified checkpoint without discarding paths",()=>{
 const partial=discoverNative(reader,"a",{maxStates:1});
 assert.equal(partial.exhaustive,false);
 const resumed=discoverNative(reader,"a",{checkpoint:partial.checkpoint});
 assert.deepEqual(resumed,discoverNative(reader,"a"));
 const forged=structuredClone(partial.checkpoint);forged.frontier=[];
 assert.throws(()=>discoverNative(reader,"a",{checkpoint:forged}),/Invalid source discovery checkpoint/);
});
