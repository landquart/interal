import {readFileSync} from "node:fs";
import {collectCandidates} from "../lexical-identity-stage-4.2/federated.mjs";
import {sha256,verifyGitBlob} from "../lexical-identity-stage-4.2/persistence.mjs";
import {compileGraph,digest} from "./graph.mjs";
import {etymdbClaim,wikiClaims,vasmerClaims,morphologyClaims,mergeClaims,bindReviewedEtymDB} from "./claims.mjs";

const read=name=>readFileSync(new URL(name,import.meta.url));
const stage42=JSON.parse(read("../lexical-identity-stage-4.2/input-lock.json"));
const developmentBytes=read("../experimental-stage-3.2/reviewed-cases.json");
const developmentGitBlob=verifyGitBlob(developmentBytes,stage42.inputs.find(x=>x.path.endsWith("/reviewed-cases.json")).gitBlobSha);
const development=JSON.parse(developmentBytes).rows;
if (development.some(x=>x.role!=="development_diagnostic")) throw Error("Development-only replay");
const fixtureBytes=read("../evidence_graph/fixtures/records.ndjson");
const fixtureGitBlob=verifyGitBlob(fixtureBytes,stage42.inputs.find(x=>x.path.endsWith("/records.ndjson")).gitBlobSha);
const config=JSON.parse(readFileSync(process.argv[2],"utf8"));
const lock=JSON.parse(read("../lexical-identity-stage-4.2/corpus-lock.json"));
const records=new Map(), inventories=new Map();
const unique=(key,value)=>{if(!records.has(key)) records.set(key,value);};

for (const row of development) {
  const {observations,relations,sourceStatus}=await collectCandidates(config,row.language,row.lemma);
  for (const source of sourceStatus) {
    if (source.status==="not_applicable") continue;
    const {id,status,reason,receipt:r}=source;
    inventories.set(id,{status,reason:reason??null,coverage:r?.sources??null,
      partition:r?.partition??null,logicalSHA256:r?.logicalObservationSHA256??r?.logicalProjectionSHA256??null});
  }
  for (const o of observations) {
    if (o.source==="Wiktextract") unique("wiki:"+o.recordId,wikiClaims(o));
    if (o.source==="Vasmer") unique("vasmer:"+o.recordId,vasmerClaims(o));
    if (["GLeMM","MorphyNet","UDer"].includes(o.source) && !records.has(o.raw.id)) unique(o.raw.id,morphologyClaims(o.raw));
  }
  for (const group of relations.values()) {
    for (const claim of group) {
      const key="etymdb:"+claim.locator.line;
      if (!records.has(key)) unique(key,etymdbClaim(claim,lock.etymdb.revision));
    }
  }
}
function summarize(bundle) {
  const {claims,evidence}=bundle;
  if (claims.some(x=>x.establishesPath!==false)) throw Error("Source claim became a proof edge");
  const sourceOf=new Map(evidence.map(x=>[x.id,x.source]));
  const bySource={};
  for (const record of evidence) (bySource[record.source]??={records:0,claims:0,types:{},rawTypes:{}}).records++;
  for (const claim of claims) {
    const dst=bySource[sourceOf.get(claim.evidence)];
    dst.claims++;
    dst.types[claim.type]=(dst.types[claim.type]??0)+1;
    dst.rawTypes[claim.rawType]=(dst.rawTypes[claim.rawType]??0)+1;
  }
  return {bySource,evidence:evidence.length,claims:claims.length,logicalSHA256:digest(bundle)};
}
const fixtureSummary=summarize(mergeClaims(fixtureBytes.toString("utf8").trim().split("\n").map(raw=>morphologyClaims(JSON.parse(raw)))));
const bindings=JSON.parse(read("source-bindings.json"));
const reviewed=JSON.parse(read("reviewed-graph.json"));
const exactResults=bindings.map(binding=>{
  const group=records.get("etymdb:"+binding.physicalLine);
  if (!group) throw Error("Reviewed physical source row missing");
  const document=reviewed.evidence.find(e=>e.id===binding.documentary);
  const edge=bindReviewedEtymDB(group,binding,document);
  const graph=compileGraph({...reviewed,evidence:[...reviewed.evidence,group.evidence],edges:[...reviewed.edges,edge]});
  if (!graph.paths({from:edge.from,to:edge.to}).paths.some(p=>p.steps.includes(edge.id))) throw Error("Bound relationship failed explicit scope");
  return {id:edge.id,type:edge.type,nativeEndpoints:edge.nativeEndpoints,locator:group.evidence.locator,evidenceSHA256:group.evidence.sha256};
});
const sourceAmbiguity=[...records.values()].filter(g=>g.evidence.source==="EtymDB"&&
  g.claims.some(c=>c.participants.child==="695806")).map(g=>({
  line:g.evidence.locator.line,rawType:g.claims[0].rawType,nativeEndpoints:g.claims[0].participants,
  reason:"native article marked bran; cannot bind to sound or possessive by spelling"
}));
let morphologyProjection=null;
if (process.argv[3]||process.argv[4]) {
  const projected=readFileSync(process.argv[3]);
  const receipt=JSON.parse(readFileSync(process.argv[4],"utf8"));
  if (sha256(projected)!==receipt.projectedSHA256||receipt.developmentGitBlob!==developmentGitBlob) {
    throw Error("Morphology projection does not match verified files and development scope");
  }
  const selected=projected.length?projected.toString("utf8").trimEnd().split("\n").map(JSON.parse):[];
  if (selected.length!==receipt.inputs.reduce((sum,row)=>sum+row.selected,0)) throw Error("Morphology record count mismatch");
  for (const record of selected) if(!records.has(record.id)) unique(record.id,morphologyClaims(record));
  morphologyProjection=receipt;
  for (const source of ["MorphyNet","UDer"]) inventories.set(source,{
    status:"verified_development_projection",logicalSHA256:receipt.projectedSHA256
  });
}
const result={scope:"93 permitted development probes; unique source claims; archival morphology excerpts independently counted",
  developmentGitBlob,fixtureGitBlob,probes:development.length,sourceInventory:Object.fromEntries([...inventories.entries()].sort()),
  replay:summarize(mergeClaims([...records.values()])),morphologyFixture:fixtureSummary,
  automaticallyPromoted:0,explicitSourceBindings:exactResults,sourceAmbiguity,morphologyProjection,independentTestUsed:false,productionChanged:false};
console.log(JSON.stringify(result,null,2));
