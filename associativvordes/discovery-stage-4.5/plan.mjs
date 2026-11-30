import assert from "node:assert/strict";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {completeRegistry} from "../national-correspondence-stage-4.4/complete-registry.mjs";
import {compileGraph} from "../historical-analysis-stage-4.3/graph.mjs";
import {LANGS,digest,cmp} from "./engine.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const canonicalForm=s=>s.normalize("NFD").replace(/[\u0304\u0306]/gu,"").normalize("NFC");
const grammarMeanings={"root:interal:scriber:write":"писать","root:interal:poner:put":"класть, помещать","stage44:element:solu":"решать, разрешать","stage44:element:inter":"между","stage44:element:-ment":"результат действия","root:interal:struct:grammar":"структура, строение"};
const canonical=(id,aliases)=>aliases[id]??id;
export function buildPlans(nativeReport){
 const {unified,report}=completeRegistry();
 const meta=json("../national-correspondence-stage-4.4/documentary-annotations.json").familyMetadata;
 const old=json("../national-correspondence-stage-4.4/review-data.json");
 const projection=json("../national-correspondence-stage-4.4/search-projections.json");
 const graph=json("../historical-analysis-stage-4.3/reviewed-graph.json");compileGraph(graph);
 const aliases=unified.elementAliases,plans=new Map();
 for(const f of meta.rows){
  const found=unified.expanded.records.find(x=>x.familyId===f.familyId);assert.ok(found);
  const elementId=canonical(found.normativeId,aliases);
  assert.ok(!plans.has(elementId));
  plans.set(elementId,{elementId,familyId:f.familyId,form:f.form,kind:f.reportedKind,meaning:f.meaning,keys:[],graphSeeds:[],nativeCandidates:[],reviewedSeeds:[]});
 }
 for(const e of old.elements){
  const elementId=canonical(e.id,aliases);if(plans.has(elementId))continue;
  const meaning=grammarMeanings[elementId];assert.ok(meaning,elementId);
  plans.set(elementId,{elementId,familyId:null,form:e.form,kind:e.kind,meaning,keys:[],graphSeeds:[],nativeCandidates:[],reviewedSeeds:[]});
 }
 for(const g of Object.values(report.registry).flat()){
  if(g.status!=="confirmed")continue;
  const p=plans.get(canonical(g.elementId,aliases));assert.ok(p);
  for(const d of g.decisions){
   if(d.status!=="confirmed"||!d.checks?.localizable||!d.span)continue;
   const form=d.surface??g.nationalForm;
   if(!/^\p{L}[\p{L}\p{M}]*$/u.test(form))continue;
   p.reviewedSeeds.push({form,query:{elementId:p.elementId,language:g.language,lemma:g.lemma,lexemeId:g.lexemeId,senseId:g.senseId,nationalForm:g.nationalForm,span:d.span}});
  }
 }
 const nodes=new Map(graph.nodes.map(n=>[n.id,n]));
 for(const e of graph.edges.filter(e=>e.type==="normative_anchor"&&e.status==="proven")){
  const p=plans.get(canonical(e.from,aliases));if(!p)continue;
  p.graphSeeds.push({nodeId:e.to,origin:{channel:"etymological",edgeId:e.id,evidence:e.evidence}});
  for(const s of graph.edges.filter(s=>s.from===e.to&&s.status==="proven"&&["present_stem","supine_stem","other_derived_stem"].includes(s.type))){
   const n=nodes.get(s.to);
   for(const language of LANGS)p.keys.push({language,form:canonicalForm(n.form),origin:{channel:"historical_stem",edgeId:s.id,anchor:e.id,evidence:s.evidence}});
  }
 }
 for(const h of projection.historical){
  const p=[...plans.values()].find(x=>x.familyId===h.familyId);assert.ok(p&&p.form===h.normativeForm);
  for(const language of LANGS)p.keys.push({language,form:h.form,origin:{channel:"historical_stem",type:h.type,scope:"search proposal only",evidence:h.evidence}});
 }
 // Reuse explicitly attested historical bases and supine/present stems from
 // the old 4.4 original controls, with provenance, not fabricated clipping.
 for(const row of old.rows){
  const p=plans.get(canonical(row.elementId,aliases));if(!p)continue;
  for(const h of row.history??[]){
   if(!["present_stem","supine_stem","other_derived_stem"].includes(h.relation)||h.kind!=="stem")continue;
   assert.ok(h.evidence?.length);
   for(const language of LANGS)p.keys.push({language,form:canonicalForm(h.form),origin:{channel:"historical_stem",type:h.relation,review:row.id,evidence:h.evidence}});
  }
 }
 const script=projection.crossScript;
 function transliterate(form){
  let keys=[""];for(const c of form.toLowerCase()){if(!script.letters[c])return [];keys=keys.flatMap(k=>script.letters[c].map(v=>k+v))}return [...new Set(keys)].sort(cmp);
 }
 for(const p of plans.values()){
  const bases=[{form:p.form,origin:{channel:"normative"}},...p.keys.filter(x=>x.language==="ru"&&x.origin.channel==="historical_stem")];
  for(const b of bases)for(const form of transliterate(b.form))p.keys.push({language:"ru",form,origin:{channel:"cross_script",input:b.form,inputOrigin:b.origin,evidence:script.evidence}});
 }
 if(nativeReport){
  assert.equal(nativeReport.schema,"interal-stage44-native-discovery/1");assert.equal(nativeReport.summary.allExhaustive,true);assert.equal(nativeReport.productionChanged,false);assert.equal(nativeReport.independentTestUsed,false);
  const byAnchor=new Map(nativeReport.graphs.map(g=>[g.anchorId,g]));
  for(const f of nativeReport.families){
   const p=[...plans.values()].find(x=>x.familyId===f.familyId);assert.ok(p);
   for(const anchorId of f.anchorIds){
    const g=byAnchor.get(anchorId);assert.ok(g?.exhaustive);
    for(const c of g.candidates){
     assert.equal(c.establishesMembership,false);assert.equal(c.establishesCorrespondence,false);
     p.nativeCandidates.push({language:c.language,lemma:c.form,origin:{channel:"etymological_source_claim",anchorId,nativeId:c.id,locator:c.locator,sourceFingerprint:nativeReport.source.fingerprint,graphEdgesReference:"stage44-native-discovery report"}});
    }
   }
  }
 }
 for(const p of plans.values()){
  p.keys=[...new Map(p.keys.map(k=>[digest(k),k])).values()];
  p.reviewedSeeds=[...new Map(p.reviewedSeeds.map(k=>[digest(k),k])).values()].filter(s=>unified.lookup(s.query).status==="confirmed");
 }
 return {plans:[...plans.values()],graph,reviewEvaluator:q=>unified.lookup(q),sourceRegistryFingerprint:report.sourceRegistryFingerprint};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const native=process.argv[3]?JSON.parse(readFileSync(process.argv[3],"utf8")):undefined;
 const {plans,sourceRegistryFingerprint}=buildPlans(native);
 const result={schema:"interal-stage45-plan/1",scope:"18 open development families and distinct original stage44 controls",plans,sourceRegistryFingerprint,productionChanged:false,independentTestUsed:false};
 writeFileSync(process.argv[2],JSON.stringify(result,null,2)+"\n",{flag:"wx"});
 console.log("stage45 plan "+JSON.stringify({elements:plans.length,keys:plans.reduce((n,p)=>n+p.keys.length,0),reviewedSeeds:plans.reduce((n,p)=>n+p.reviewedSeeds.length,0),sha256:digest(result)}));
}
