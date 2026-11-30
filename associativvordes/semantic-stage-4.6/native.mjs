import assert from "node:assert/strict";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {id,stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {createRegistry,scope as correspondenceScope} from "../national-correspondence-stage-4.4/registry.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {compileDevelopment,writeAtomic} from "./development.mjs";
import {scopeKey,compileSemanticGraph,createMembershipEngine,LANGS,STATUS} from "./engine.mjs";
const json=n=>JSON.parse(readFileSync(new URL(n,import.meta.url)));
export function nativeRecords(){
 const manifest=json("native-verification.json"),archive=new Map(manifest.archives.map(a=>[a.edition,a]));
 const rows=readFileSync(new URL("native-selection.tsv",import.meta.url),"utf8").trimEnd().split("\n").map(l=>{const [key,language,lemma,edition,line,slot,rawSHA256]=l.split("\t"),a=archive.get(edition);assert.ok(a&&/^[a-f0-9]{64}$/.test(rawSHA256));assert.ok(+line>0&&+line<=a.physicalLines&&+slot>=0);return {id:key,language,lemma,edition,line:+line,slot:+slot,rawSHA256,archiveSHA256:a.archiveSHA256,revision:a.revision}});
 assert.equal(rows.length,manifest.selectedReadings);assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
 for(const a of manifest.archives)assert.equal(new Set(rows.filter(r=>r.edition===a.edition).map(r=>r.line)).size,a.checkedRecords);
 return {manifest,rows};
}
export function replayNative({graphCompiler=compileSemanticGraph}={}){
 const {manifest,rows}=nativeRecords(),dev=compileDevelopment(),notes=json("native-new-review.json"),byId=new Map(rows.map(r=>[r.id,r]));
 const plans=new Map([...dev.plan.values()].map(e=>[e.form,e]));
 const sources=[],elements=new Map(),registrar=[],queries=[],doc={schema:"stage46-native-semantic-graph/1",nodes:[],sources:[],edges:[],contrasts:[]},identities=new Map();
 for(const n of notes){
  const r=byId.get(n.id),p=plans.get(n.root);assert.ok(r&&p);
  const x=id("lexeme","Wiktextract",r.archiveSHA256,r.revision,r.language,String(r.line),"article"),s=id("sense",x,"sense:"+r.slot);
  const q={familyId:p.familyId,...(p.unregisteredScopeId?{unregisteredScopeId:p.unregisteredScopeId}:{}),elementId:p.elementId,language:r.language,lexemeId:x,senseId:s,nationalForm:n.nationalForm,lemma:r.lemma};
  const key=scopeKey(q),suffix=digest(key),src="native46:"+n.id,locator=JSON.stringify({edition:r.edition,archiveSHA256:r.archiveSHA256,line:r.line,senseSlot:r.slot,rawSHA256:r.rawSHA256});
  const fact=n.rationale+" Definition: "+n.gloss;
  const source={id:src,name:"Wiktextract / Wiktionary",version:r.revision,locator,url:"https://"+r.edition+".wiktionary.org/wiki/"+encodeURIComponent(r.lemma),summary:fact};
  sources.push(source);
  const evidence={id:src,scope:key,source:source.name,revision:r.revision,locator,url:source.url,fact,factSHA256:digest(fact),rawSHA256:r.rawSHA256,authority:"verified_documentary_record",lineage:"Wiktionary (may itself derive from earlier dictionaries)"};
  doc.sources.push(evidence);doc.nodes.push({id:"t:"+suffix,scope:key,kind:"target",language:"interal",gloss:p.meaning},{id:"s:"+suffix,scope:key,kind:"national_sense",language:r.language,lexemeId:x,senseId:s,gloss:n.gloss});
  if(n.relation)doc.edges.push({id:"sem:"+n.id,scope:key,from:"t:"+suffix,to:"s:"+suffix,type:n.relation,status:"proven",direction:"base_to_result",explanation:n.rationale,evidence:[src],review:{method:"documentary_reading_review",reviewer:"stage4.6 raw article review",rationale:n.rationale}});
  identities.set(key,{...q,exists:true,senseVerified:true,gloss:n.gloss,sources:[evidence],heads:[],sourceLocator:r,identityScope:"native_dictionary_sense"});
  elements.set(p.elementId,{id:p.elementId,form:p.form,kind:"root"});
  const row={...q,id:src,gloss:n.gloss,identityScoped:true,candidateEvidence:[src]};
  if(n.id==="new:12"){
   row.contrastHistory={branch:"native46:pausare",form:"pausare",language:"la",evidence:[src]};
   row.branchEvidence={scope:correspondenceScope(row),separateMorphologicalBase:true,rationale:n.rationale,evidence:[src]};
  }else{
   row.history=[{form:n.ancestor,language:"la",kind:"etymon",relation:"",evidence:[src]}];row.routeType="attested_ancestry";row.routeEvidence=[src];
   if(n.start===null)row.reviewState="incomplete";
   else{
    const chars=Array.from(r.lemma.normalize("NFC")),end=n.start+Array.from(n.nationalForm).length;assert.equal(chars.slice(n.start,end).join(""),n.nationalForm);
    row.span=[n.start,end];row.surface=n.nationalForm;row.parts=[...(n.start?[["unresolved",chars.slice(0,n.start).join("")]]:[]),["base",n.nationalForm],...(end<chars.length?[["unresolved",chars.slice(end).join("")]]:[])];row.boundaryMode="localized_correspondence";row.morphology=[src];
    if(n.nationalForm===p.form)row.operations=[["retain",p.form,p.form]];
    else{
     // These four Cyrillic forms are reviewed letter-by-letter
     // transliterations of their own documented borrowing lineage.
     const a=Array.from(p.form),b=Array.from(n.nationalForm),map={p:"п",a:"а",n:"н",s:"с",o:"о",u:"у",d:"д",e:"е",t:"т"};
     assert.equal(r.language,"ru");assert.equal(a.length,b.length);assert.ok(a.every((c,i)=>map[c]===b[i]));
     row.operations=a.map((c,i)=>["orthography",c,b[i],src,/[aeiouy]/.test(c)?[]:[[0,0]]]);
    }
   }
  }
  registrar.push(row);queries.push({id:n.id,q,review:n,locator:r});
 }
 const registry=createRegistry({version:"stage46-native-1",elements:[...elements.values()],sources,rows:registrar,exceptions:[]},json("../historical-analysis-stage-4.3/reviewed-graph.json"));
 const graph=graphCompiler(doc),engine=createMembershipEngine({identityLookup:q=>identities.get(scopeKey(q)),correspondenceLookup:q=>{const d=registry.get(q);return {...d,decisions:[d]}},semanticGraph:graph});
 const decisions=queries.map(x=>({...x,decision:engine.evaluate(x.q)}));
 const counts={};for(const d of decisions)counts[d.decision.status]=(counts[d.decision.status]??0)+1;
 const proposals=rows.filter(r=>!r.id.startsWith("new:")).map(r=>{const old=dev.byId.get(r.id.replace(/^original:/,""));assert.ok(old&&old.q.language===r.language&&old.q.lemma===r.lemma);return {locator:r,editorialScope:old.q,status:"reading_alignment_proposal_not_identity_equivalence",establishesMembership:false}});
 return {schema:"stage46-native-results/1",sourceReceipt:manifest.receiptSHA256,scope:"24 additional open source-reading cases, chosen and reviewed by the same agent; not independent reference",counts,byLanguage:Object.fromEntries(LANGS.map(l=>[l,decisions.filter(d=>d.q.language===l).reduce((a,d)=>(a[d.decision.status]=(a[d.decision.status]??0)+1,a),{})])),decisions,readingAlignmentProposals:proposals,workingMemberships:0,productionChanged:false,independentTestUsed:false};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){const r=replayNative();const hash=writeAtomic(process.argv[2],r);console.log("stage46 native "+JSON.stringify({counts:r.counts,byLanguage:r.byLanguage,readingProposals:r.readingAlignmentProposals.length,reportSHA256:hash,statuses:r.decisions.map(d=>[d.id,d.decision.status])}))}
