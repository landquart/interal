import assert from "node:assert/strict";
import {readFileSync,writeFileSync,mkdirSync,renameSync,existsSync,createWriteStream} from "node:fs";
import {createGzip} from "node:zlib";
import {once} from "node:events";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {performance} from "node:perf_hooks";
import {buildPlans} from "./plan.mjs";
import {discoverFamily,graphProvider,digest,LANGS} from "./engine.mjs";
import {openSource,mergeSources} from "./source-db.mjs";
import {openExternalSource} from "./external-source.mjs";
import {normalize,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {formalCandidates} from "../national-correspondence-stage-4.4/search.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
const key=(language,lemma)=>stable([language,normalize(language,lemma).exact]);
const methods=["exact_formal","approximate_formal","confirmed_allomorph","historical_stem","cross_script","etymological","derivational","morphological","etymological_source_claim","language_model","frequency","dictionary","corpus"];
const order=(a,b)=>a<b?-1:a>b?1:0;
export function scoreFamily(result,reference){
 const tasks=new Map(result.tasks.map(t=>[t.key,t])),paths=new Map(result.paths.map(p=>[p.id,p]));
 const byWord=new Map(),contribution=Object.fromEntries(methods.map(m=>[m,0])),bySource=new Map(),byLang=Object.fromEntries(LANGS.map(l=>[l,0]));
 let observations=0,attested=0,modelOnly=0,modelVerified=0;
 for(const c of result.candidates){
  assert.equal(c.establishesMembership,false);assert.equal(c.establishesCorrespondence,false);
  byLang[c.language]++;observations+=c.observations.length;attested+=Number(c.observations.length>0);
  const channels=new Set();
  for(const pid of c.paths){
   const path=paths.get(pid);assert.ok(path);
   for(const o of tasks.get(path.task)?.origins??[])channels.add(o.channel);
   if(path.kind==="morphology_source_claim")channels.add("morphological");
   if(path.kind==="reviewed_graph_target")channels.add("etymological");
  }
  for(const o of c.observations){channels.add(o.kind);const k=o.source;const e=bySource.get(k)??{observations:0,candidateWords:0};e.observations++;bySource.set(k,e)}
  for(const s of new Set(c.observations.map(o=>o.source)))bySource.get(s).candidateWords++;
  for(const m of methods)if(channels.has(m))contribution[m]++;
  if(channels.has("language_model")){
   if(![...channels].some(m=>["exact_formal","approximate_formal","confirmed_allomorph","historical_stem","cross_script","etymological","derivational","morphological","etymological_source_claim"].includes(m)))modelOnly++;
   modelVerified+=Number(c.modelVerification?.status==="attested_in_dictionary_and_corpus_inventory");
  }
  const k=key(c.language,c.lemma),r=byWord.get(k)??{channels:new Set(),observations:[],lemmas:[]};
  for(const m of channels)r.channels.add(m);r.observations.push(...c.observations);r.lemmas.push(c.lemma);byWord.set(k,r);
 }
 const rows=reference.map(r=>{
  const result=byWord.get(key(r.language,r.lemma)),channels=[...(result?.channels??[])].sort(order),freq=result?.observations.filter(o=>o.kind==="frequency")??[];
  const legacy=formalCandidates(r.normativeForm,r.lemma,r.language);
  return {...r,channels,retrieved:!!result,sourceAttested:!!result?.observations.length,legacyExact:legacy.some(x=>x.distance===0),legacyFormal:legacy.length>0,
   frequencyEvidence:freq.map(o=>({source:o.source,ipm:o.ipm,scope:o.frequencyScope})),establishesMembership:false};
 });
 const positives=rows.filter(r=>r.membership==="confirmed"),models=positives.filter(r=>r.model);
 const modelKeys=rs=>new Set(rs.map(r=>stable([r.language,r.model]))).size;
 const allomorphKeys=rs=>new Set(rs.map(r=>stable([r.language,r.correspondence]))).size;
 // High-frequency stratum is descriptive only, with an explicit diagnostic
 // boundary (IPM>=100 in one available source); it never filters discovery.
 const high=positives.filter(r=>r.frequencyEvidence.some(f=>f.ipm>=100));
 const score={positive:positives.length,retrieved:positives.filter(r=>r.retrieved).length,sourceAttested:positives.filter(r=>r.sourceAttested).length,
  baselineExact:positives.filter(r=>r.legacyExact).length,baselineFormal:positives.filter(r=>r.legacyFormal).length,
  modelReference:modelKeys(models),modelRetrieved:modelKeys(models.filter(r=>r.retrieved)),allomorphReference:allomorphKeys(positives),allomorphRetrieved:allomorphKeys(positives.filter(r=>r.retrieved)),
  highFrequencyReference:high.length,highFrequencyRetrieved:high.filter(r=>r.retrieved).length,
  negativeExposed:rows.filter(r=>r.membership==="rejected"&&r.retrieved).length,
  perChannel:Object.fromEntries(methods.map(m=>[m,positives.filter(r=>r.channels.includes(m)).length])),
  cumulative:Object.fromEntries(methods.map((m,i)=>[m,positives.filter(r=>r.channels.some(c=>methods.slice(0,i+1).includes(c))).length])),
  missed:positives.filter(r=>!r.retrieved).map(r=>r.id)};
 return {candidateWords:result.candidates.length,sourceAttestedWords:attested,observations,paths:result.paths.length,byLanguage:byLang,bySource:Object.fromEntries(bySource),channelContribution:contribution,modelOnly,modelVerified,score,referenceRows:rows};
}
async function writeGzip(path,result){
 const tmp=path+".partial",out=createWriteStream(tmp,{flags:"wx"}),gzip=createGzip({level:3});gzip.pipe(out);
 const write=async value=>{if(!gzip.write(JSON.stringify(value)+"\n"))await once(gzip,"drain")};
 for(const t of result.tasks)await write({kind:"task",data:t});
 for(const p of result.paths)await write({kind:"path",data:p});
 for(const c of result.candidates)await write({kind:"candidate",data:c});
 for(const p of result.unresolvedProposals)await write({kind:"unresolved_proposal",data:p});
 gzip.end();await once(out,"close");renameSync(tmp,path);
}
export async function run({dbs,externalDbs=[],output,nativePath,modelPath}){
 const native=nativePath?JSON.parse(readFileSync(nativePath,"utf8")):undefined;
 const source=mergeSources([...dbs.map(openSource),...externalDbs.map(openExternalSource)]),{plans,graph,reviewEvaluator,sourceRegistryFingerprint}=buildPlans(native),provider=graphProvider(graph);
 const dev=json("../experimental-stage-3.2/reviewed-cases.json");
 assert.ok(dev.rows.every(r=>r.role==="development_diagnostic"));
 const models=modelPath?JSON.parse(readFileSync(modelPath,"utf8")):[];
 assert.ok(models.every(m=>plans.some(p=>p.elementId===m.elementId)));
 mkdirSync(output,{recursive:true});
 const started=performance.now(),results=[];
 try{
  for(const plan of plans){
   const start=performance.now();
   const result=discoverFamily({plan,source,graph:provider,reviewedSeeds:plan.reviewedSeeds,reviewEvaluator,modelCache:models.filter(m=>m.elementId===plan.elementId)});
   assert.ok(result.exhaustive);assert.equal(result.frontier.length,0);
   const ref=dev.rows.filter(r=>r.family_id===plan.familyId).map(r=>({id:r.id,language:r.language,lemma:r.lemma,membership:r.membership_status,model:r.proposed_model,correspondence:r.proposed_correspondence,normativeForm:plan.form}));
   const score=scoreFamily(result,ref),file=encodeURIComponent(plan.elementId)+".ndjson.gz";
   await writeGzip(join(output,file),result);
   const row={elementId:plan.elementId,familyId:plan.familyId,form:plan.form,exhaustive:true,states:result.processed,stats:result.stats,elapsedMs:Math.round(performance.now()-start),file,...score};
   results.push(row);const {referenceRows,bySource,...small}=row;console.log("stage45 family "+JSON.stringify(small));
  }
 }finally{source.close()}
 const aggregate=Object.fromEntries(["positive","retrieved","sourceAttested","baselineExact","baselineFormal","modelReference","modelRetrieved","allomorphReference","allomorphRetrieved","highFrequencyReference","highFrequencyRetrieved","negativeExposed"].map(k=>[k,results.reduce((n,r)=>n+r.score[k],0)]));
 const summary={schema:"interal-stage45-corpus-discovery/1",scope:"all words in supplied locked finite source inventories for 18 open development families plus original controls; word-level retrieval",sourceFingerprint:source.fingerprint,sourceRegistryFingerprint,inventory:source.inventory,plans:plans.length,aggregate,
 candidateWords:results.reduce((n,r)=>n+r.candidateWords,0),observations:results.reduce((n,r)=>n+r.observations,0),paths:results.reduce((n,r)=>n+r.paths,0),
 byLanguage:Object.fromEntries(LANGS.map(l=>[l,results.reduce((n,r)=>n+r.byLanguage[l],0)])),
 channelContribution:Object.fromEntries(methods.map(m=>[m,results.reduce((n,r)=>n+r.channelContribution[m],0)])),
 perChannel:Object.fromEntries(methods.map(m=>[m,results.reduce((n,r)=>n+r.score.perChannel[m],0)])),
 cumulative:Object.fromEntries(methods.map(m=>[m,results.reduce((n,r)=>n+r.score.cumulative[m],0)])),
 elapsedMs:Math.round(performance.now()-started),peakRssBytes:process.resourceUsage().maxRSS*1024,
 modelOnly:results.reduce((n,r)=>n+r.modelOnly,0),modelVerified:results.reduce((n,r)=>n+r.modelVerified,0),
 automaticallyConfirmedNewMembers:0,results,productionChanged:false,independentTestUsed:false};
 writeFileSync(join(output,"receipt.json"),JSON.stringify(summary,null,2)+"\n",{flag:"wx"});
 const {results:_,inventory:__,...short}=summary;console.log("stage45 summary "+JSON.stringify(short));
 return summary;
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
 const opts={dbs:[],externalDbs:[]};
 for(const a of process.argv.slice(2)){const i=a.indexOf("="),k=a.slice(0,i),v=a.slice(i+1);if(k==="db")opts.dbs.push(v);else if(k==="externalDb")opts.externalDbs.push(v);else if(["output","nativePath","modelPath"].includes(k))opts[k]=v;else throw Error("Unknown option "+k)}
 await run(opts);
}
