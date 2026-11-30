import {readFileSync} from "node:fs";
import {lookupObservations,etymologicalRelations} from "./stream-index.mjs";
import {rankAlignments} from "./alignment.mjs";
import {normalize,stable} from "./identity.mjs";
import {verifyGitBlob} from "./persistence.mjs";
const path=process.argv[2];if(!path)throw Error("database required");
const sourcePath="associativvordes/experimental-stage-3.2/reviewed-cases.json";
const lock=JSON.parse(readFileSync(new URL("input-lock.json",import.meta.url),"utf8"));
const bytes=readFileSync(new URL("../../"+sourcePath,import.meta.url));verifyGitBlob(bytes,lock.inputs.find(x=>x.path===sourcePath).gitBlobSha);
const doc=JSON.parse(bytes);const rows=[];
for(const c of doc.rows){
 if(c.role!=="development_diagnostic")throw Error("nondevelopment row");
 const left={language:c.language,lemma:c.lemma,pos:c.pos,definition:c.sense,definitionLanguage:"en",branch:c.etymological_path,branchLanguage:"etymological-notation",lineage:c.evidence.map(e=>doc.sources[e]?.dependency_group).filter(Boolean)};
 const observations=lookupObservations(path,c.language,c.lemma);
 const relations=new Map(observations.filter(o=>o.source==="EtymDB").map(o=>[o.recordId,etymologicalRelations(path,o.nativeLexemeKey).claims]));
 const options=observations.map(o=>({id:o.source+":"+o.recordId,language:o.language,lemma:o.lemma,pos:o.pos,definition:o.definition??null,definitionLanguage:o.definitionLanguage??null,definitionKind:o.definitionKind??null,branch:(relations.get(o.recordId)??[]).filter(r=>r.child.nativeId===o.nativeLexemeKey).flatMap(r=>r.parents.map(p=>p.raw[3])),branchLanguage:o.source==="EtymDB"?"etymological-notation":null,lineage:o.sourceLineage?.map(l=>l.dependency).filter(Boolean)??[]}));
 const ranks=Object.fromEntries(["formal","context","dictionary","hybrid"].map(m=>[m,rankAlignments(left,options,m)]));
 const candidates=observations.map(o=>({id:o.source+":"+o.recordId,source:o.source,form:o.lemma,nativeId:o.nativeLexemeKey??null,locator:o.locator,sourceDiscriminant:o.branchKey??null,gloss:o.source==="EtymDB"?o.definition??null:null,relations:o.source==="EtymDB"?(relations.get(o.recordId)??[]).map(r=>({type:r.type,child:r.child.nativeId,parents:r.parents.map(p=>({id:p.nativeId,language:p.language,form:p.raw[3]})),locator:r.locator})):[],ranks:Object.fromEntries(Object.entries(ranks).map(([m,rs])=>[m,rs.find(r=>r.id===o.source+":"+o.recordId).rank]))}));
 rows.push({id:c.id,language:c.language,lemma:c.lemma,pos:c.pos,gloss:c.sense,candidates});
}
const byLanguage={};for(const r of rows){const q=byLanguage[r.language]??={cases:0,withCandidates:0,candidates:0,exactCanonical:0};q.cases++;q.withCandidates+=+!!r.candidates.length;q.candidates+=r.candidates.length;q.exactCanonical+=+r.candidates.some(x=>normalize(r.language,x.form).canonical===normalize(r.language,r.lemma).canonical)}
// EtymDB excerpt is CC BY-SA 4.0, pinned source/revision, row locators; Vasmer raw text is not output.
const report={schema:"stage42-development-probe-v1",scope:"stage 3.2 development diagnostics only; retrieval coverage, not identity accuracy",independentTest:false,sourceLicense:"EtymDB 2.1 CC BY-SA 4.0, Fourrier & Sagot; https://github.com/clefourrier/EtymDB/tree/878e5a55627048c6ed414a7b23739fe2385bd723",byLanguage,rows};
console.log(JSON.stringify(report));
