import {DatabaseSync} from "node:sqlite";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import {readFileSync,writeFileSync,mkdirSync,renameSync,mkdtempSync,rmSync,existsSync,realpathSync,openSync,closeSync,writeSync} from "node:fs";
import {dirname,join,resolve,relative,isAbsolute,sep} from "node:path";
import {pathToFileURL} from "node:url";
import {normalize,stable,id} from "./identity.mjs";
import {verifyGitBlob,sha256} from "./persistence.mjs";
import {decodeObservation} from "./stream-index.mjs";
const lock=JSON.parse(readFileSync(new URL("legacy-lock.json",import.meta.url),"utf8"));
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const sorted=a=>[...a].sort(cmp);
function outside(path,repo){const base=realpathSync(repo),target=resolve(path),r=relative(base,target);if(!r||(!r.startsWith(".."+sep)&&r!==".."&&!isAbsolute(r)))throw Error("legacy output inside checkout");return target}
function checked(bytes,name){const d=lock.files[name];if(!d||bytes.length!==d.bytes)throw Error("legacy source size mismatch "+name);verifyGitBlob(bytes,d.gitBlobSha);return bytes}
export async function acquireLegacy(path,repo=process.cwd()){
 const root=outside(path,repo);mkdirSync(root,{recursive:true});
 for(const name of sorted(Object.keys(lock.files))){const f=join(root,name);if(existsSync(f)){checked(readFileSync(f),name);continue}
 const url="https://raw.githubusercontent.com/landquart/interal/"+lock.commit+"/"+lock.prefix+name;
 const r=await fetch(url);if(!r.ok)throw Error("legacy download "+r.status+" "+name);const bytes=checked(Buffer.from(await r.arrayBuffer()),name);mkdirSync(dirname(f),{recursive:true});const tmp=f+".partial-"+process.pid;writeFileSync(tmp,bytes,{flag:"wx"});renameSync(tmp,f)}
 return root;
}
export function loadLegacy(path){
 const data={},sourceFiles={};for(const name of sorted(Object.keys(lock.files))){const bytes=checked(readFileSync(join(path,name)),name);sourceFiles[name]={...lock.files[name],sha256:sha256(bytes)};data[name]=JSON.parse(name.endsWith(".gz")?gunzipSync(bytes).toString("utf8"):bytes.toString("utf8"))}
 const manifest=data["generated/manifest.json"];if(manifest.production_enabled!==false||manifest.schema_version!==6)throw Error("unexpected V6 snapshot status");
 for(const [name,d] of Object.entries(sourceFiles)){if(name==="catalog.json"){if(d.sha256!==manifest.catalog_sha256)throw Error("catalog digest mismatch")}else if(name.startsWith("generated/")&&name!=="generated/manifest.json"){if(d.sha256!==manifest.artifacts[name.slice(10)])throw Error("legacy manifest digest mismatch "+name)}}
 return {commit:lock.commit,files:sourceFiles,catalog:data["catalog.json"],heads:data["generated/heads.json.gz"],edges:data["generated/edges.json.gz"],links:data["generated/lemma-head-links.json.gz"],memberships:data["generated/memberships.json.gz"],baseline:data["generated/baseline-memberships.json.gz"],corrections:data["generated/correction-verdicts.json.gz"],data};
}
export function legacyHeadReferences(legacy,lemmaId){
 return legacy.links.map((row,index)=>({row,index})).filter(x=>x.row.lemma_id===lemmaId).map(({row,index})=>({link:row,linkRef:{commit:legacy.commit,path:lock.prefix+"generated/lemma-head-links.json.gz",blob:legacy.files["generated/lemma-head-links.json.gz"].gitBlobSha,index},head:legacy.heads.find(h=>h.id===row.head_id)??null,status:"legacy_exact_reference",establishesNewAlignment:false}));
}
function unique(items,key,label){if(!Array.isArray(items))throw Error("invalid "+label);const out=new Map();for(const x of items){const k=x[key];if(typeof k!=="string"||!k||out.has(k))throw Error("duplicate or invalid "+label+" id "+k);out.set(k,x)}return out}
export function makeLegacyMigration({legacyRoot,corpus,output,repo=process.cwd()}){
 const target=outside(output,repo);mkdirSync(dirname(target),{recursive:true});if(existsSync(target))throw Error("immutable migration target exists");
 const l=loadLegacy(legacyRoot),families=unique(l.catalog.families,"id","family"),heads=unique(l.heads,"id","head"),lemmas=new Map(),findings={unknownHead:0,unknownFamily:0,headLanguageMismatch:0,missingLemmaId:0,missingWord:0},kindCounts={},statusCounts={},aliasIds=new Set();let aliasCount=0;
 for(const f of families.values()){for(const a of f.aliases??[]){aliasCount++;aliasIds.add(stable([f.id,a]))}for(const a of f.legacy_ids??[])aliasIds.add(stable([f.id,"legacy",a]))}
 for(const h of heads.values())kindCounts[h.identity_kind]=(kindCounts[h.identity_kind]??0)+1;
 for(const [table,rows] of [["edges",l.edges],["links",l.links],["memberships",l.memberships],["baseline",l.baseline],["corrections",l.corrections]]){
 if(!Array.isArray(rows))throw Error("invalid legacy table "+table);
 rows.forEach((r,index)=>{
  if(table!=="baseline"&&table!=="corrections"){if(r.head_id&&!heads.has(r.head_id))findings.unknownHead++;if(r.family_id&&!families.has(r.family_id))findings.unknownFamily++;if(r.head_id&&r.language&&heads.has(r.head_id)&&heads.get(r.head_id).language!==r.language)findings.headLanguageMismatch++}
  if(r.status)statusCounts[table+":"+r.status]=(statusCounts[table+":"+r.status]??0)+1;
  if(table==="edges")return;
  if(typeof r.lemma_id!=="string"||!r.lemma_id){findings.missingLemmaId++;return}
  if(!lemmas.has(r.lemma_id))lemmas.set(r.lemma_id,{id:r.lemma_id,forms:new Map(),refs:[]});
  const q=lemmas.get(r.lemma_id);q.refs.push({table,index,headId:r.head_id??null,familyId:r.family_id??null,status:r.status??null});
  if(typeof r.language==="string"&&typeof r.word==="string"&&r.word.trim()){const key=stable([r.language,r.word]);q.forms.set(key,{language:r.language,word:r.word})}else findings.missingWord++;
 })
 }
 const db=new DatabaseSync(corpus,{readOnly:true}),cache=new Map(),tmp=mkdtempSync(join(dirname(target),".legacy-partial-"));let fd=null;
 try{
 const q=db.prepare("SELECT o.observation FROM lookup k JOIN observations o ON o.source=k.source AND o.physical=k.physical WHERE k.language=? AND k.key=? ORDER BY o.source,o.physical");
 function candidates(form){const key=stable([form.language,form.word]);if(cache.has(key))return cache.get(key);let n;try{n=normalize(form.language,form.word)}catch{return []}
 const found=new Map();for(const k of n.keys)for(const r of q.iterate(form.language,k)){const o=decodeObservation(r.observation),ns=[o.source,o.resource,o.revision,o.language,o.recordId,o.role];const oid=id("observation",...ns);found.set(oid,{observationId:oid,lexemeId:o.observationKind==="form_only"?null:id("lexeme",...ns),source:o.source,sourceRecordId:o.recordId,locator:o.locator,exactCanonical:normalize(o.language,o.lemma).canonical===n.canonical,status:"candidate_only"})}
 const result=[...found.values()].sort((a,b)=>cmp(a.observationId,b.observationId));cache.set(key,result);return result}
 const stats={unresolved:0,singleCandidate:0,multipleCandidates:0,conflictingLegacyForms:0,byLanguage:{}},hash=createHash("sha256"),written=new Set();fd=openSync(join(tmp,"lemma-migration.jsonl"),"wx");
 for(const key of sorted(lemmas.keys())){const old=lemmas.get(key),forms=[...old.forms.values()].sort((a,b)=>cmp(stable(a),stable(b))),options=new Map();for(const form of forms)for(const c of candidates(form))options.set(c.observationId,c);
 const count=options.size,status=count===0?"unresolved":count===1?"singleCandidate":"multipleCandidates";stats[status]++;if(forms.length>1)stats.conflictingLegacyForms++;
 for(const lang of new Set(forms.map(x=>x.language))){const v=stats.byLanguage[lang]??={lemmaIds:0,unresolved:0,singleCandidate:0,multipleCandidates:0};v.lemmaIds++;v[status]++}
 const line=stable({lemmaId:key,oldForms:forms,oldRefs:old.refs,candidates:[...options.values()].sort((a,b)=>cmp(a.observationId,b.observationId)),status,confirmedAlignment:false,establishesMembership:false})+"\n";
 writeSync(fd,line);hash.update(line);written.add(key)}
 closeSync(fd);fd=null;
 const idDigest=ids=>sha256(stable(sorted(ids)));const before=idDigest(lemmas.keys()),after=idDigest(written);if(before!==after||written.size!==lemmas.size)throw Error("legacy lemma ID loss");
 const report={version:"stage42-legacy-migration/1",sourceCommit:l.commit,sourceFiles:l.files,counts:{families:families.size,heads:heads.size,edges:l.edges.length,links:l.links.length,memberships:l.memberships.length,baselineMemberships:l.baseline.length,corrections:l.corrections.length,lemmaIds:lemmas.size,aliases:aliasCount,aliasAndLegacyRefs:aliasIds.size},headKinds:kindCounts,statusCounts,findings,candidateCoverage:stats,idDigests:{families:idDigest(families.keys()),heads:idDigest(heads.keys()),lemmasBefore:before,lemmasAfter:after,aliases:idDigest(aliasIds)},migrationSHA256:hash.digest("hex"),sourceIDsChanged:0,confirmedNewAlignments:0,productionChanged:false,independentTest:false};
 writeFileSync(join(tmp,"receipt.json"),JSON.stringify(report,null,2)+"\n",{flag:"wx"});renameSync(tmp,target);return report;
 }finally{if(fd!==null)closeSync(fd);db.close();rmSync(tmp,{recursive:true,force:true})}
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){const [action,...args]=process.argv.slice(2);if(action==="fetch")await acquireLegacy(args[0]);else if(action==="migrate"){const opt=Object.fromEntries(args.map(x=>{const i=x.indexOf("=");if(i<1)throw Error("expected key=value");return [x.slice(0,i),x.slice(i+1)]}));console.log(JSON.stringify(makeLegacyMigration(opt),null,2))}else throw Error("fetch or migrate required")}
