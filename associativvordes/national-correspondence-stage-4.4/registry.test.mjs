import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {createRegistry} from "./registry.mjs";
import {approximateLimit,formalCandidates} from "./search.mjs";

const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)));
const data=read("review-data.json");
const base=read("../historical-analysis-stage-4.3/reviewed-graph.json");
const controls=read("controls.json");
const registry=createRegistry(data,base);
const rows=new Map(data.rows.map(r=>[r.id,r]));
const decision=id=>registry.get(rows.get(id));

test("all documentary cases replay their reviewed result and exact boundaries",()=>{
  for(const c of controls.cases) {
    const result=decision(c.id);
    assert.equal(result.id,c.id);
    assert.equal(result.establishesMembership,false);
    if(c.expected===null) {
      assert.ok(["unresolved","unsupported"].includes(result.status),c.id);
    } else assert.equal(result.status,c.expected,c.id);
    if(c.span) {
      assert.deepEqual(result.span,c.span,c.id);
      assert.ok(result.checks.locality&&result.checks.structuralPreservation&&result.checks.morphology&&result.checks.localizable,c.id);
      const actual=Array.from(result.lemma).slice(...result.span).join("");
      assert.equal(actual,result.surface,c.id);
    }
  }
});

test("validation keys include the normative element, language, lexeme and sense",()=>{
  const r=rows.get("en-script");
  for(const candidate of [{...r,elementId:"stage44:element:ped"},{...r,language:"de"},
    {...r,lexemeId:"other"},{...r,senseId:"different"},{...r,lemma:"transcript"},
    {...r,span:[1,6]},{...r,nationalForm:"scrit"},{...r,senseId:undefined}]) {
    assert.equal(registry.get(candidate).status,"unsupported");
  }
  const pending=rows.get("fr-reglement-payment");
  assert.equal(registry.discover(pending).documented.length,0);
  assert.ok(registry.discover({elementId:r.elementId,language:r.language,lemma:"scribe"}).formal.length);
});

test("stage 4.3 packet carries the original agere-to-act path across a short root",()=>{
  const r=decision("en-act");
  assert.equal(r.historical.status,"requires_4_4");
  assert.equal(r.historical.target.id,"en-act");
  assert.ok(r.historical.relations.some(e=>e.id==="latin-act-action"));
  assert.ok(r.paradigm.some(e=>e.id==="latin-ag-supine"&&e.type==="supine_stem"));
  assert.ok(r.paradigmEvidence.length);
  const candidates=registry.discover(rows.get("en-act"));
  assert.equal(candidates.formal.length,0);
  assert.equal(candidates.documented[0].nationalForm,"act");
});

test("edit distance never vetoes a verified cross-script or superseding form",()=>{
  const input=rows.get("ru-script");
  const candidates=registry.discover(input);
  assert.deepEqual(candidates.formal,[]);
  assert.equal(candidates.documented[0].nationalForm,"скрипт");
  assert.deepEqual(decision("es-escrito").span,[0,6]);
  assert.equal(decision("es-escrito").nationalForm,"scrit");
  assert.equal(decision("es-escrito").surface,"escrit");
});

test("erosion removes structural support despite the preserved historical route",()=>{
  for(const id of ["es-reja","en-pioneer","en-vamp"]) {
    const r=decision(id);
    assert.equal(r.status,"deformed");
    assert.ok(r.historical.route.paths.length);
    assert.equal(r.checks.structuralPreservation,false);
    assert.equal(r.checks.localizable,false);
    assert.equal(registry.discover(rows.get(id)).documented.length,0);
  }
  const fake=structuredClone(data);
  delete fake.rows.find(r=>r.id==="es-reja").operations;
  assert.throws(()=>createRegistry(fake,base),/documented loss/);
});

test("spelling and segmentation alone do not resolve branch or function",()=>{
  const dent=rows.get("en-dent-indent");
  assert.ok(registry.discover(dent).formal.some(c=>c.distance===0));
  assert.equal(registry.get(dent).status,"accidental");
  const adverb=decision("fr-ment-manner"), noun=decision("fr-ment-result");
  assert.equal(adverb.checks.localizable,true);
  assert.equal(adverb.checks.functional,false);
  assert.equal(noun.checks.functional,true);
  assert.ok(registry.discover(rows.get("fr-ment-result")).formal.some(c=>c.form==="ment"));
  assert.equal(decision("fr-interstellaire").checks.functional,true);
});

test("similarity never overrides a missing alignment, route, or segmentation",()=>{
  for(const property of ["operations","history","parts"]){
    const copy=structuredClone(data);
    const entry=copy.rows.find(r=>r.id==="en-script");
    delete entry[property];
    // Preserve the independently cited operation evidence while removing only
    // the historical route. Otherwise the new scope guard correctly rejects
    // the invalid input before the missing-route assertion can run.
    if(property==="history")entry.morphology.push("dcc");
    assert.equal(createRegistry(copy,base).get(entry).status,"unsupported");
  }
  const copy=structuredClone(data);
  const row=copy.rows.find(r=>r.id==="en-script");
  row.reviewState="contradictory";
  assert.equal(createRegistry(copy,base).get(row).status,"unresolved");
});

test("an application of a grammar exception is bound to the reviewed scope",()=>{
  assert.equal(decision("en-position").exception.id,"grammar:poner:position");
  assert.equal(decision("en-structure").exception.id,"grammar:struct:structure");
  const copy=structuredClone(data);
  copy.rows.find(r=>r.id==="en-script").exception="grammar:poner:position";
  assert.throws(()=>createRegistry(copy,base),/belongs to another reading/);
});

test("a boundary, evidence reference, and reflex mapping are validated",()=>{
  for(const contaminate of [
    r=>{r.span=[0,5];},
    r=>{r.morphology=["undefined-source"];},
    r=>{r.operations[1][4]=[[0,0],[0,1]];},
  ]) {
    const copy=structuredClone(data);
    contaminate(copy.rows.find(r=>r.id==="en-script"));
    assert.throws(()=>createRegistry(copy,base),/Span does not locate|Missing documented evidence|Invalid consonant reflex/);
  }
});

test("reported statuses are separated and callers cannot mutate the source registry",()=>{
  const {confirmed,rejected,pending}=registry.snapshot();
  assert.deepEqual([confirmed.length,rejected.length,pending.length],[15,6,3]);
  confirmed[0].nationalForm="mutated";
  assert.equal(decision("en-script").nationalForm,"script");
  assert.equal(createRegistry(data,base).registryFingerprint,registry.registryFingerprint);
});

test("search thresholds operate on the normative length including very short exact forms",()=>{
  assert.deepEqual([0,1,2,3,4,5,6,8,9,11,12,16,31].map(approximateLimit),
    [null,null,null,null,1,1,2,2,2,2,3,4,7]);
  assert.ok(formalCandidates("a","de-A","fr").some(c=>c.span[0]===3&&c.span[1]===4&&c.distance===0));
  assert.equal(formalCandidates("abc","axc","en").length,0);
  assert.ok(formalCandidates("regul","reglar","es").some(c=>c.form==="regl"&&c.distance===1));
  const large=formalCandidates("abcdefghijkl","abqdefghqjkl","en");
  assert.ok(large.some(c=>c.form.length===12&&c.distance===2));
  assert.ok(large.every(c=>c.establishesCorrespondence===false));
});

test("search uses NFC with code-point spans and does not cross punctuation",()=>{
  assert.ok(formalCandidates("règl","re\u0300glement","fr").some(c=>c.form==="règl"&&c.distance===0&&c.span[1]===4));
  assert.equal(formalCandidates("regul","re-gul","fr").some(c=>c.form.includes("-")),false);
  assert.deepEqual(formalCandidates("ó","Ωó","es").map(c=>c.span),[[1,2]]);
});

test("reused 4.3 lexeme-level path requires an exact independently reviewed reading binding",()=>{
  for(const [key,value] of [["lexemeId","other"],["senseId","another reading"],["gloss","statute"],["development","other"]]){
    const copy=structuredClone(data);
    copy.rows.find(r=>r.id==="en-act")[key]=value;
    assert.throws(()=>createRegistry(copy,base),/historical reading binding/);
  }
  assert.throws(()=>createRegistry(data,base,{historicalBindings:[]}),/historical reading binding/);
  assert.match(registry.historicalBindingFingerprint,/^[a-f0-9]{64}$/);
});

test("incomplete or conflicting review cannot become confirmed or a final rejection",()=>{
  for(const id of ["en-script","es-reja"]){
    for(const state of ["incomplete","contradictory"]){
      const copy=structuredClone(data);
      const entry=copy.rows.find(r=>r.id===id);
      entry.reviewState=state;
      assert.equal(createRegistry(copy,base).get(entry).status,"unresolved");
    }
  }
});

test("4.3 other_derived_stem enum is accepted by the paradigm adapter (synthetic interface fixture)",()=>{
  const fixture=structuredClone(base);
  fixture.edges.find(e=>e.id==="latin-ag-supine").type="other_derived_stem";
  const result=createRegistry(data,fixture).get(rows.get("en-act"));
  assert.equal(result.paradigm[0].type,"other_derived_stem");
  assert.equal(result.status,"confirmed");
});

test("historical graph independently discovers an unregistered normative element and lexeme",()=>{
  const result=registry.discoverHistorical({elementId:"root:interal:audir:hear",language:"en",lemma:"audit"});
  assert.equal(result.exhaustive,true);
  assert.equal(result.candidates.length,1);
  const c=result.candidates[0];
  assert.equal(c.targetId,"en-audit");
  assert.equal(c.scope,"lexeme_or_affix_only");
  assert.equal(c.status,"requires_review");
  assert.equal(c.establishesCorrespondence,false);
  assert.equal(c.establishesMembership,false);
  assert.ok(c.packet.route.paths.some(p=>p.steps.includes("audit-loan")));
  assert.equal(registry.get({elementId:"root:interal:audir:hear",language:"en",lexemeId:"en-audit",
    senseId:"unknown",nationalForm:"aud"}).status,"unsupported");
});

test("historical discovery preserves lexical scope and reports a budget-limited search",()=>{
  const request={elementId:"root:interal:ager:act",language:"en",lemma:"act",targetId:"en-act"};
  const result=registry.discoverHistorical({...request,lexemeId:"wrong",senseId:"wrong"});
  assert.equal(result.candidates[0].scope,"lexeme_or_affix_only");
  assert.equal(result.candidates[0].establishesCorrespondence,false);
  const limited=registry.discoverHistorical({...request,maxStates:1});
  assert.equal(limited.exhaustive,false);
  assert.equal(limited.candidates.length,0);
  assert.equal(limited.unresolved.length,1);
  assert.equal(registry.discoverHistorical({...request,language:"fr"}).candidates.length,0);
  assert.equal(registry.discoverHistorical({elementId:"root:interal:ager:act",language:"en",lemma:"son",targetId:"en-son"}).candidates.length,0);
});

test("documented structural erosion is classified without a preassigned exclusion verdict",()=>{
  for(const id of ["es-reja","en-pioneer","en-vamp"]){
    const copy=structuredClone(data),row=copy.rows.find(r=>r.id===id);
    const evidence=row.exclusion.evidence,rationale=row.exclusion.reason;
    delete row.exclusion;
    row.deformationEvidence={absenceOfLocalizableReflex:true,rationale,evidence,
      scope:JSON.stringify([row.elementId,row.language,row.lexemeId,row.senseId])};
    const result=createRegistry(copy,base).get(row);
    assert.equal(result.status,"deformed");
    assert.equal(result.reason,"documented_structural_erosion_without_localizable_reflex");
    assert.ok(result.historical.route.paths.length);
    assert.equal(result.checks.structuralPreservation,false);
    assert.equal(result.checks.localizable,false);
    // Missing historical or structural information is not proof of deformation.
    const missing=structuredClone(copy),incomplete=missing.rows.find(r=>r.id===id);
    delete incomplete.history;
    assert.equal(createRegistry(missing,base).get(incomplete).status,"unresolved");
    const wrong=structuredClone(copy);wrong.rows.find(r=>r.id===id).deformationEvidence.scope="other reading";
    assert.throws(()=>createRegistry(wrong,base),/exact reading/);
  }
});

test("a documented operation cannot borrow an unrelated article from the same registry",()=>{
 const copy=structuredClone(data),row=copy.rows.find(r=>r.id==="en-script");
 row.operations.find(o=>o[0]!=="retain")[3]="dle-reja";
 assert.throws(()=>createRegistry(copy,base),/Operation evidence must belong to this reviewed reading/);
});
