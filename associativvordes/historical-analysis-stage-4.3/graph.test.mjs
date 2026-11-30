import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {test} from "node:test";
import {join} from "node:path";
import {compileGraph,correspondencePacket} from "./graph.mjs";
import {cacheSnapshot,loadSnapshot} from "./cache.mjs";
import {morphologyClaims,mergeClaims} from "./claims.mjs";
import {surfaceFromDerivation} from "./segmentation.mjs";
import {scopeIdentity} from "./identity-bridge.mjs";
import {build} from "../lexical-identity-stage-4.2/identity.mjs";
import {wiktextract} from "../lexical-identity-stage-4.2/adapters.mjs";

const data=JSON.parse(readFileSync(new URL("reviewed-graph.json",import.meta.url)));
const graph=compileGraph(data);
const path=(g,from,to,opts={})=>g.paths({from,to,...opts});

test("attested direction, historical stems, morphological boundaries and distinct branches",()=>{
  assert.equal(path(graph,"en-regulate","en-deregulate").paths[0].derivations[0].formation,"prefixal");
  assert.equal(path(graph,"en-deregulate","en-regulate").status,"unresolved");
  assert.equal(path(graph,"la-agere","la-act").paths[0].steps[0],"latin-ag-supine");
  assert.equal(path(graph,"la-agere","la-ag").paths[0].steps[0],"latin-ag-present");
  assert.equal(path(graph,"la-sonus","fr-poss").status,"unresolved");
  assert.equal(path(graph,"oe-sunu","de-sohn").status,"unresolved");
  assert.equal(path(graph,"de-sohn","de-soehne").status,"unresolved");
  assert.equal(path(graph,"fr-pain","fr-panure").paths[0].steps.length,2);
  assert.equal(path(graph,"ru-pan","ru-panir").status,"unresolved");
  assert.equal(graph.analysis("fr-paner")[0].segments[0].span,null);
  assert.deepEqual(graph.analysis("es-salero")[0].segments[1].span,[3,6]);
  assert.equal(path(graph,"fr-panner","fr-paner").paths[0].steps[0],"paner-spelling");
});

test("all alternative evidence and uncertain routes remain visible",()=>{
  assert.equal(path(graph,"proto-gpan","ru-pan").status,"unresolved");
  assert.equal(graph.alternatives("proto-gpan")[0].status,"hypothesized");
  const conflicting=structuredClone(data);
  const original=conflicting.edges.find(e=>e.id==="en-prefix");
  conflicting.edges.push({...original,id:"fixture-contradiction",status:"contradictory"});
  const g=compileGraph(conflicting);
  assert.equal(path(g,"en-regulate","en-deregulate").paths.length,0);
  assert.deepEqual(g.alternatives("en-regulate").map(e=>e.status),["contradictory","contradictory"]);
  const reversed=structuredClone(data);
  reversed.edges.push({...original,id:"fixture-reverse",from:original.to,to:original.from});
  assert.equal(path(compileGraph(reversed),"en-regulate","en-deregulate").paths.length,0);
  const optional=structuredClone(data);
  optional.edges.find(e=>e.id==="es-salt-vessel").status="unknown";
  assert.equal(path(compileGraph(optional),"es-sal","es-salero").status,"unresolved");
});

test("independent evidence edges preserve parallel paths and exhausted queries have explicit status",()=>{
  const copy=structuredClone(data);
  const original=copy.edges.find(e=>e.id==="en-prefix");
  copy.edges.push({...original,id:"test-second-source"});
  const g=compileGraph(copy);
  const result=path(g,"en-regulate","en-deregulate");
  assert.equal(result.paths.length,2);
  result.paths.length=0;
  assert.equal(path(g,"en-regulate","en-deregulate").paths.length,2);
  assert.deepEqual(path(g,"en-regulate","en-deregulate",{maxStates:1}).status,"partial");
  const component=copy.edges.find(e=>e.id==="railroad-rail");
  component.transition.kind="boundary";
  const h=compileGraph(copy);
  assert.equal(path(h,"en-rail","en-railroad").status,"unresolved");
  assert.equal(path(h,"en-road","en-railroad").status,"proven_path");
});

test("a raw or machine claim cannot authorize a route; fictitious spans fail",()=>{
  const guessed=structuredClone(data);
  guessed.evidence.find(e=>e.id==="en-de").authority="hypothesis";
  assert.throws(()=>compileGraph(guessed),/requires documentary review/);
  const invalid=structuredClone(data);
  invalid.analyses.find(a=>a.node==="es-salero").segments[0].form="salir";
  assert.throws(()=>compileGraph(invalid),/does not match surface/);
});

test("content-addressed persistence and 4.4 packet replay",()=>{
  const reordered=Object.fromEntries(Object.entries(data).map(([key,rows])=>[key,[...rows].reverse()]));
  assert.equal(compileGraph(reordered).fingerprint,graph.fingerprint);
  const dir=mkdtempSync(join(tmpdir(),"interal-stage43-"));
  try {
    const cache=cacheSnapshot(dir,graph);
    assert.equal(cacheSnapshot(dir,compileGraph(reordered)),cache);
    const loaded=loadSnapshot(cache,graph.fingerprint);
    const result=correspondencePacket(loaded,{element:"root:interal:ager:act",anchor:"la-agere",target:"en-act"});
    assert.equal(result.status,"requires_4_4");
    assert.equal(result.establishesMembership,false);
    assert.equal(path(graph,"root:interal:ager:act","en-act").status,"unresolved");
    writeFileSync(cache,"{}");
    assert.throws(()=>cacheSnapshot(dir,graph));
  } finally {rmSync(dir,{recursive:true,force:true});}
});

test("existing morphology records keep their native direction, argument IDs and provenance",()=>{
  const url=new URL("../evidence_graph/fixtures/records.ndjson",import.meta.url);
  const records=readFileSync(url,"utf8").trim().split("\n").map(JSON.parse);
  const groups=records.map(morphologyClaims);
  const bundle=mergeClaims([...groups,...groups]);
  assert.ok(bundle.claims.some(c=>c.type==="morphological_relatedness"&&c.direction==="unknown"));
  assert.ok(bundle.claims.some(c=>c.type==="composition"&&c.direction==="published_sources_to_target"&&c.participants.sources.length===2));
  assert.ok(bundle.claims.some(c=>c.type==="inflection"));
  assert.ok(bundle.claims.every(c=>c.establishesPath===false));
});

test("4.2 identity scopes are explicit and do not manufacture a lexical head",()=>{
  const lock={revision:"isolated-unit-fixture",sha256:"a".repeat(64),definitionLanguage:"ru"};
  const o=wiktextract({lang_code:"fr",word:"son",pos:"noun",senses:[{glosses:["звук"]}]},lock,1);
  const registry=build([o]);
  const [{lexemeId,senseId}]=registry.snapshot().observations;
  assert.deepEqual(scopeIdentity(registry,{language:"fr",form:"son"},{lexemeId,senseId}),{lexemeId,senseId,heads:[]});
  assert.throws(()=>scopeIdentity(registry,{language:"en",form:"son"},{lexemeId,senseId}),/scope mismatch/);
});


test("reviewed prefix, suffix and historical route yield supported offsets only",()=>{
  assert.deepEqual(surfaceFromDerivation(graph,"en-prefix").segments.map(s=>s.span),[[0,2],[2,10]]);
  assert.deepEqual(surfaceFromDerivation(graph,"es-salt-vessel").segments.map(s=>s.span),[[0,3],[3,6]]);
  assert.equal(surfaceFromDerivation(graph,"fr-bread-verb").status,"historical_or_unsegmented");
  const copy=structuredClone(data);
  copy.edges.find(e=>e.id==="en-prefix").surfaceAffixes={prefixes:["pre"]};
  assert.equal(surfaceFromDerivation(compileGraph(copy),"en-prefix").status,"historical_or_unsegmented");
});
