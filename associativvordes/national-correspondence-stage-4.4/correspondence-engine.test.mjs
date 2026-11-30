import test from "node:test";
import assert from "node:assert/strict";
import {replayEngine,auditEngine,createNativeWordIndex} from "./correspondence-engine.mjs";
const {engine,report}=replayEngine();
const groups=Object.values(report.registry).flat();
const find=id=>groups.find(g=>g.decisions.some(d=>d.id===id));
const query=g=>({elementId:g.elementId,language:g.language,lemma:g.lemma,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm});
test("all reviewed scopes survive the integrated discovery and evaluation path",()=>{
 const a=auditEngine();assert.equal(a.records,127);assert.equal(a.matching,127);assert.equal(a.identitylessDecisions,0);
 assert.deepEqual(a.counts,{confirmed:73,rejected:47,pending:7});
});
test("the historical and Cyrillic search projections are available through the normal interface",()=>{
 for(const id of ["et32:case:006","et32:case:007","et32:case:060","et32:case:064","fresh:ru-regularnyi"]){
  const g=find(id);assert.ok(g);
  const r=engine.discover(query(g));
  assert.ok(r.candidates.some(x=>["documented_historical_stem","cross_script_key"].includes(x.channel)));
  assert.equal(r.reviewed.find(x=>x.nationalForm===g.nationalForm).decision.status,"confirmed");
 }
});
test("candidate strings do not authorize unknown readings and existing deformations remain rejected",()=>{
 for(const id of ["es-reja","en-pioneer","en-vamp"]){
  const g=find(id);assert.equal(engine.evaluate(query(g)).status,"deformed");
  assert.equal(engine.evaluate({...query(g),senseId:"unknown"}).status,"unsupported");
 }
 const g=find("et32:case:007"),q=query(g);
 assert.equal(engine.discover({elementId:q.elementId,language:q.language,lemma:"tactile"}).reviewed.length,0);
 assert.equal(engine.evaluate({...q,span:[1,3]}).status,"unsupported");
 assert.throws(()=>engine.discover({elementId:q.elementId,language:q.language,lemma:q.lemma,lexemeId:q.lexemeId}),/Both exact/);
});
test("raw native search remains optional and explicitly incomplete when absent",()=>{
 const g=find("et32:case:007");
 const r=engine.discover(query(g));
 assert.equal(r.native.status,"not_supplied");assert.equal(r.native.exhaustive,false);
 assert.throws(()=>createNativeWordIndex({schema:"bad"},"revision"));
});

test("mandatory-control forms are available as exact search hypotheses for new words",()=>{
 for(const [id,word,key] of [["en-script","transcription","script"],["it-scrivere","scrivania","scriv"],["ru-script","скриптовый","скрипт"],["en-solve","solvent","solv"]]){
  const g=find(id);assert.ok(g);
  const r=engine.discover({elementId:g.elementId,language:g.language,lemma:word});
  const hit=r.candidates.find(c=>c.channel==="reviewed_form_key"&&c.form===key);
  assert.ok(hit,word);assert.ok(hit.projection.origins.some(o=>o.decisionId===id));
  assert.equal(hit.establishesCorrespondence,false);assert.equal(hit.establishesMembership,false);
  assert.equal(r.reviewed.length,0);
  assert.equal(engine.evaluate({elementId:g.elementId,language:g.language,lemma:word,nationalForm:key,lexemeId:"unreviewed",senseId:"unreviewed"}).status,"unsupported");
 }
});
test("search keys remain scoped to element and language; exclusions never generate a key",()=>{
 const g=find("en-script"),r=engine.discover({elementId:g.elementId,language:"fr",lemma:"script"});
 assert.equal(r.candidates.some(c=>c.channel==="reviewed_form_key"&&c.projection.key==="script"),false);
 const a=find("es-reja"),b=engine.discover({elementId:a.elementId,language:a.language,lemma:a.lemma});
 assert.equal(b.candidates.some(c=>c.channel==="reviewed_form_key"&&c.projection.key==="reja"),false);
});
