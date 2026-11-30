import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {normalize,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {verifyGitBlob} from "../lexical-identity-stage-4.2/persistence.mjs";
import {formalCandidates} from "./search.mjs";
import {createProjectionSearch} from "./projection-search.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const langs=["en","de","fr","es","it","ru"];
const norm=(language,word)=>normalize(language,word).exact;
const key=(language,word)=>stable([language,norm(language,word)]);

export function candidateAudit(native,development,fresh,controls,meta){
 assert.equal(native.schema,"interal-stage44-native-discovery/1");
 assert.equal(native.source.revision,json("../lexical-identity-stage-4.2/corpus-lock.json").etymdb.revision);
 assert.equal(native.productionChanged,false);assert.equal(native.independentTestUsed,false);
 assert.equal(native.summary.allExhaustive,true);assert.equal(native.summary.automaticallyConfirmed,0);
 const families=new Map(native.families.map(x=>[x.familyId,x]));
 const graphs=new Map(native.graphs.map(x=>[x.anchorId,x]));
 const elements=new Map(meta.rows.map(x=>[x.familyId,x]));
 const index=new Map();
 for(const [familyId,f] of families){
  assert.ok(elements.has(familyId));
  const map=new Map();
  for(const anchorId of f.anchorIds){
   const g=graphs.get(anchorId);assert.ok(g?.exhaustive);
   for(const c of g.candidates){
    assert.equal(c.establishesCorrespondence,false);
    assert.equal(c.establishesMembership,false);
    const k=key(c.language,c.form),matches=map.get(k)??[];
    matches.push({nativeId:c.id,anchorId,locator:c.locator,sourceRevision:native.source.revision});
    map.set(k,matches);
   }
  }
  index.set(familyId,map);
 }
 const rows=development.rows.filter(r=>r.role==="development_diagnostic");
 const freshElements=new Map(fresh.elements.map(x=>[x.id,x.familyId]));
 const freshControls=new Map(controls.map(x=>[x.id,x.expected]));
 const frame=rows.map(r=>({id:r.id,cohort:"stage3.2",familyId:r.family_id,language:r.language,lemma:r.lemma,
   reference:r.correspondence_status,classes:r.classes}));
 for(const r of fresh.rows){
  const expected=freshControls.get(r.id);
  assert.ok(["confirmed","different_branch","unresolved"].includes(expected));
  frame.push({id:r.id,cohort:"fresh-documentary",familyId:freshElements.get(r.elementId),language:r.language,lemma:r.lemma,
    reference:expected==="confirmed"?"admissible":expected==="unresolved"?"unresolved":"inadmissible",classes:[]});
 }
 // Reference labels are read exclusively for scoring, never by the two discovery functions.
 const search=createProjectionSearch(json("search-projections.json"),json("../historical-analysis-stage-4.3/reviewed-graph.json"),meta);
 const records=frame.map(r=>{
  const root=elements.get(r.familyId)?.form;
  assert.ok(root&&index.has(r.familyId));
  const formal=formalCandidates(root,r.lemma,r.language);
  const historical=index.get(r.familyId).get(key(r.language,r.lemma))??[];
  const projections=search({familyId:r.familyId,language:r.language,word:r.lemma}).filter(x=>["documented_historical_stem","cross_script_key"].includes(x.channel));
  const stem=projections.some(x=>x.channel==="documented_historical_stem"),crossScript=projections.some(x=>x.channel==="cross_script_key");
  return {...r,formal:formal.length>0,native:historical.length>0,union:formal.length>0||historical.length>0,stem,crossScript,
    expandedUnion:formal.length>0||historical.length>0||stem||crossScript,projections,
    historicalCandidates:historical,establishesCorrespondence:false,establishesMembership:false};
 });
 const summarize=rows=>{
  const positive=rows.filter(r=>r.reference==="admissible"),negative=rows.filter(r=>r.reference==="inadmissible");
  return {total:rows.length,positive:positive.length,negative:negative.length,unresolved:rows.length-positive.length-negative.length,
    methods:Object.fromEntries(["formal","native","union","stem","crossScript","expandedUnion"].map(m=>[m,{
      positiveRetrieved:positive.filter(r=>r[m]).length,positiveWordRecall:positive.length?positive.filter(r=>r[m]).length/positive.length:null,
      negativeWordExposure:negative.filter(r=>r[m]).length,negativeWordExposureRate:negative.length?negative.filter(r=>r[m]).length/negative.length:null,
      unresolvedRetrieved:rows.filter(r=>r.reference==="unresolved"&&r[m]).length}]))};
 };
 return {schema:"interal-stage44-native-candidate-audit/1",scope:"word-level candidate retrieval on open development only, not correspondence classification",
   interpretation:"An inadmissible reading can share a lemma with an admissible reading. Negative word exposure is not a false correspondence acceptance. No sense-level precision or recall is inferred.",
   sourceFingerprint:native.source.fingerprint,projectionFingerprint:digest(json("search-projections.json")),overall:summarize(records),
   missedPositive:records.filter(r=>r.reference==="admissible"&&!r.expandedUnion).map(r=>({id:r.id,lemma:r.lemma,familyId:r.familyId})),
   byCohort:Object.fromEntries(["stage3.2","fresh-documentary"].map(c=>[c,summarize(records.filter(r=>r.cohort===c))])),
   byLanguage:Object.fromEntries(langs.map(l=>[l,summarize(records.filter(r=>r.language===l))])),
   records,productionChanged:false,independentTestUsed:false};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const native=JSON.parse(readFileSync(process.argv[2],"utf8"));
 const devBytes=readFileSync(new URL("../experimental-stage-3.2/reviewed-cases.json",import.meta.url));
 const lock=json("../lexical-identity-stage-4.2/input-lock.json");
 verifyGitBlob(devBytes,lock.inputs.find(x=>x.path.endsWith("/reviewed-cases.json")).gitBlobSha);
 const report=candidateAudit(native,JSON.parse(devBytes),json("fresh-review.json"),json("fresh-controls.json"),json("documentary-annotations.json").familyMetadata);
 const content=JSON.stringify(report,null,2)+"\n";
 writeFileSync(process.argv[3],content,{flag:"wx"});
 const {records,...summary}=report;
 console.log("native candidate audit "+JSON.stringify({...summary,reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
