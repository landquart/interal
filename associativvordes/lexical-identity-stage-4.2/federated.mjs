import {DatabaseSync} from "node:sqlite";
import {spawn} from "node:child_process";
import {createInterface} from "node:readline";
import {fileURLToPath,pathToFileURL} from "node:url";
import {resolve} from "node:path";
import {build,adaptMorphology,normalize,pos,stable,id} from "./identity.mjs";
import {lookupObservations,etymologicalRelations} from "./stream-index.mjs";
import {lookupMorphObservations} from "./morph-index.mjs";
import {rankAlignments} from "./alignment.mjs";
const langs=["de","en","es","fr","it","ru"];
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const sort=(a)=>a.sort((x,y)=>cmp(stable(x),stable(y)));
const oid=o=>id("observation",o.source,o.resource,o.revision,o.language,o.recordId,o.role);
export function observationUnion(groups){
 const found=new Map();for(const group of groups)for(const o of group){const key=oid(o),old=found.get(key);if(old&&stable(old)!==stable(o))throw Error("conflicting observation "+key);found.set(key,o)}
 return [...found.entries()].sort((a,b)=>cmp(a[0],b[0])).map(x=>x[1]);
}
function receipt(path){const db=new DatabaseSync(path,{readOnly:true});try{return JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value)}finally{db.close()}}
async function glemm(path,word){
 const p=spawn("python3",[fileURLToPath(new URL("glemm_offline.py",import.meta.url)),"lookup","--db",path,"--word",word],{stdio:["ignore","pipe","inherit"]});let failure=null;
 const done=new Promise(res=>{p.once("error",e=>{failure=e;res()});p.once("close",c=>{if(c!==0)failure=Error("GLeMM lookup failed "+c);res()})});
 const out=[];try{for await(const line of createInterface({input:p.stdout,crlfDelay:Infinity}))out.push(...adaptMorphology(JSON.parse(line)));await done;if(failure)throw failure;return out}finally{if(p.exitCode===null)p.kill()}
}
// These signatures represent source claims only. Undirected co-attestation never establishes derivation or identity.
export function sourceMorphologyFeatures(o){
 const ns=o.raw?.body?.normalized,features=[];
 if(ns&&Array.isArray(ns.lexemes)&&o.existingLexemeId){
  const entries=new Map(ns.lexemes.map(x=>[x.id,x]));
  for(const claim of ns.claims??[]){
   if(!Array.isArray(claim.participants)||!claim.participants.includes(o.existingLexemeId)||claim.participants.length<2||!claim.participants.every(x=>entries.has(x)))continue;
   const parts=claim.participants.map(x=>{const p=entries.get(x);return {language:p.language,lemma:normalize(p.language,p.lemma).canonical,pos:pos(p.pos??p.native_pos).upos}});
   const unordered=sort([...parts]);
   features.push({kind:"reported_morphological_pair",participants:unordered});
   features.push({kind:"reported_typed_relation",type:claim.type??null,direction:claim.direction??"unknown",participants:claim.direction==="directed"?parts:unordered,parameters:claim.parameters??null});
  }
 }
 for(const form of o.forms??[])if(form.derivational_model===false)features.push({kind:"reported_inflection",language:o.language,lemma:normalize(o.language,o.lemma).canonical,form:normalize(o.language,form.form).canonical,grammar:form.tags??null});
 const unique=new Map(features.map(x=>[stable(x),x]));return [...unique.entries()].sort((a,b)=>cmp(a[0],b[0])).map(x=>x[1]);
}
function feature(o,relations,sense=null){
 const rs=relations.filter(r=>r.child.nativeId===o.nativeLexemeKey);
 const lineage=o.sourceLineage??[];const dictionaryRefs=o.sourceIdentified===true&&o.nativeLexemeKey!=null?[{source:o.source,revision:o.revision,resource:o.resource,entryId:o.nativeLexemeKey}]:[];
 const slots=o.senses??[];const one=slots.length===1?slots[0]:null;
 // A multi-sense article must not contribute the best gloss of an unrelated meaning.
 const definition=sense?sense.definition??null:slots.length>1?null:one?one.definition??null:o.definition??null;
 const definitionLanguage=sense?sense.definitionLanguage??null:slots.length>1?null:one?one.definitionLanguage??o.definitionLanguage??null:o.definitionLanguage??null;
 return {id:sense?sense.id:oid(o),language:o.language,lemma:o.lemma,pos:o.pos,definition,definitionLanguage,definitionKind:o.definitionKind??null,branch:rs.length?rs.flatMap(r=>r.parents.map(p=>p.raw[3])):null,branchLanguage:rs.length?"etymological-notation":null,morphology:sourceMorphologyFeatures(o),dictionaryRefs,lineage:[...new Set(lineage.flatMap(l=>l?[l.dependency??l.upstream??null]:[]).filter(Boolean))].sort()}
}
export async function collectCandidates(config,language,word){
 normalize(language,word);if(!Array.isArray(config.sources))throw Error("explicit source inventory required");
 const groups=[],statuses=[],seen=new Set(),relations=new Map();
 for(const spec of config.sources){
  if(typeof spec.id!=="string"||seen.has(spec.id)||!["corpus","morphology","glemm"].includes(spec.kind))throw Error("invalid source inventory");seen.add(spec.id);
  if(spec.languages&&!spec.languages.includes(language)){statuses.push({id:spec.id,status:"not_applicable"});continue}
  if(!spec.path){if(typeof spec.unavailableReason!=="string"||!spec.unavailableReason.trim())throw Error("missing unavailable reason");statuses.push({id:spec.id,status:"unavailable",reason:spec.unavailableReason});continue}
  const r=receipt(spec.path);let observations;
  // A receipt is a provenance claim. The source must have been built by the pinned replay; it is not a new linguistic proof.
  if(r.productionChanged!==false||r.independentTest!==false)throw Error("unexpected index receipt");
  if(spec.kind==="corpus"){
   if(r.version!=="stage42-corpus-index-v1")throw Error("wrong corpus receipt");
   observations=lookupObservations(spec.path,language,word);
   for(const o of observations)if(o.source==="EtymDB"&&o.nativeLexemeKey!=null)relations.set(oid(o),etymologicalRelations(spec.path,o.nativeLexemeKey).claims);
  }else if(spec.kind==="morphology"){
   if(r.partition!==spec.partition||typeof r.recordsSHA256!=="string")throw Error("wrong morphology partition receipt");
   observations=lookupMorphObservations(spec.path,language,word);
  }else {
   if(r.status!=="PASS"||r.language!==language||r.partition!==spec.partition)throw Error("wrong GLeMM receipt");
   observations=await glemm(spec.path,word);
  }
  groups.push(observations);statuses.push({id:spec.id,status:"queried",observations:observations.length,receipt:r,coverage:r.sources??null});
 }
 const observations=observationUnion(groups);
 return {observations,relations,sourceStatus:statuses.sort((a,b)=>cmp(a.id,b.id))};
}
export function candidateView({observations,relations=new Map(),sourceStatus=[]},language,word,context={},review={}){
 const registry=build(observations,review.decisions??[],review.heads??[],review.relations??[]),snapshot=registry.snapshot();
 const n=normalize(language,word),obsById=new Map(snapshot.observations.map(o=>[o.id,o])),senseById=new Map(snapshot.senses.map(s=>[s.id,s]));
 const matched=observations.filter(o=>o.language===language&&o.observationKind!=="form_only"&&normalize(language,o.lemma).keys.some(k=>n.keys.includes(k)));
 const matching=matched.map(o=>feature(o,relations.get(oid(o))??[]));
 const senseOptions=matched.flatMap(o=>(obsById.get(oid(o))?.senseIds??[]).map(k=>feature(o,relations.get(oid(o))??[],senseById.get(k))));
 const ranks=options=>Object.fromEntries(["formal","context","dictionary","hybrid"].map(m=>[m,rankAlignments({...context,language,lemma:word},options,m)]));
 return {snapshot,lemmatization:registry.lemmatize(language,word),aliases:registry.aliasLookup(language,word),ranks:ranks(matching),senseRanks:ranks(senseOptions),relations:[...relations.entries()].sort((a,b)=>cmp(a[0],b[0])),sourceStatus,productionChanged:false,independentTest:false};
}
export async function query(config,language,word,context={},review={}){return candidateView(await collectCandidates(config,language,word),language,word,context,review)}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
 const {readFileSync}=await import("node:fs");const [config,language,word]=process.argv.slice(2);if(!config||!langs.includes(language)||!word)throw Error("config.json language word required");
 console.log(JSON.stringify(await query(JSON.parse(readFileSync(config,"utf8")),language,word)));
}
