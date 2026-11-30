import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {createHash} from "node:crypto";
import {readFileSync,createReadStream,existsSync,renameSync,unlinkSync,statSync} from "node:fs";
import {createInterface} from "node:readline";
import {createGunzip,inflateRawSync} from "node:zlib";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {stable,id,normalize} from "../lexical-identity-stage-4.2/identity.mjs";
import {LANGS,blocks,compileMatcher,digest} from "./engine.mjs";
import {LANGUAGE_SOURCES,CATEGORY_ORDER} from "../js/config-frequency-sources.js";
import {normalizeLanguageSource} from "../js/language-source-descriptor.js";
const sha=async path=>{const h=createHash("sha256");for await(const b of createReadStream(path))h.update(b);return h.digest("hex")};
const pin=JSON.parse(readFileSync(new URL("../lexical-identity-stage-4.2/corpus-lock.json",import.meta.url)));
const gitBlob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const noPermission={establishesMembership:false,establishesCorrespondence:false};
const sourceKinds=new Set(["frequency","dictionary","etymology","morphology","corpus"]);
const nfc=s=>s.normalize("NFC");
export function createWriter(path){
 assert.ok(!existsSync(path));const db=new DatabaseSync(path);
 db.exec("PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;PRAGMA temp_store=FILE;PRAGMA cache_size=-65536;CREATE TABLE words(language TEXT,lemma TEXT,search_key TEXT,PRIMARY KEY(language,lemma)) WITHOUT ROWID;CREATE TABLE records(language TEXT,lemma TEXT,id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE relations(language TEXT,lemma TEXT,target_id TEXT,id TEXT,payload TEXT,PRIMARY KEY(language,lemma,id,target_id)) WITHOUT ROWID;CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);BEGIN");
 const putWord=db.prepare("INSERT OR IGNORE INTO words VALUES(?,?,?)"),putRecord=db.prepare("INSERT INTO records VALUES(?,?,?,?)"),putRel=db.prepare("INSERT OR IGNORE INTO relations VALUES(?,?,?,?,?)");
 let records=0,relations=0;
 function add(r){
  assert.ok(LANGS.includes(r.language)&&typeof r.lemma==="string"&&r.lemma.trim()&&typeof r.id==="string"&&r.id&&r.source&&r.revision&&r.locator!=null&&sourceKinds.has(r.kind));
  assert.equal(r.establishesCorrespondence,false);assert.equal(r.establishesMembership,false);
  r={...r,lemma:nfc(r.lemma)};putWord.run(r.language,r.lemma,normalize(r.language,r.lemma).exact);putRecord.run(r.language,r.lemma,r.id,stable(r));records++;
 }
 function relate(e){
  assert.ok(e.language&&e.lemma&&e.targetId&&e.id&&e.locator!=null);
  putRel.run(e.language,nfc(e.lemma),e.targetId,e.id,stable(e));relations++;
 }
 function finish(inventory){
  assert.ok(inventory.length&&inventory.every(x=>x.id&&x.status));
  db.exec("CREATE INDEX record_word ON records(language,lemma);CREATE INDEX word_search ON words(language,search_key);");
  const receipt={schema:"interal-stage45-source-db/1",inventory,records,relations,words:db.prepare("SELECT count(*) n FROM words").get().n,byLanguage:db.prepare("SELECT language,count(*) words FROM words GROUP BY language ORDER BY language").all(),productionChanged:false,independentTestUsed:false};
  receipt.fingerprint=digest(receipt);
  db.prepare("INSERT INTO metadata VALUES('receipt',?)").run(stable(receipt));
  db.exec("COMMIT");assert.equal(db.prepare("PRAGMA quick_check").get().quick_check,"ok");
  db.close();return receipt;
 }
 return {add,relate,finish,close:()=>db.close()};
}
export function openSource(path){
 const db=new DatabaseSync(path,{readOnly:true}),receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
 const {fingerprint,...body}=receipt;assert.equal(digest(body),fingerprint);
 assert.equal(receipt.schema,"interal-stage45-source-db/1");assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
 const lookup=db.prepare("SELECT payload FROM records WHERE language=? AND lemma=? ORDER BY id");
 const neighbor=db.prepare("SELECT e.payload,r.payload target FROM relations e JOIN records r ON r.id=e.target_id WHERE e.language=? AND e.lemma=? ORDER BY e.id,e.target_id");
 return {fingerprint,receipt,inventory:receipt.inventory,close:()=>db.close(),*search(language,form,mode){
  const b=blocks(form,language,mode);assert.ok(b.length&&b.every(Boolean));
  const where=b.map(()=>"(instr(search_key,?)>0)").join(" OR ")+" OR instr(lemma,'Σ')>0";
  const matcher=compileMatcher(form,language,mode);
  const query=db.prepare("SELECT lemma FROM words WHERE language=? AND ("+where+") ORDER BY lemma");
  for(const {lemma} of query.iterate(language,...b)){
   const hits=matcher(lemma);if(hits.length)yield {lemma,hits};
  }
 },lookup(language,lemma){return lookup.all(language,nfc(lemma)).map(r=>JSON.parse(r.payload))},
 neighbors(language,lemma){return neighbor.all(language,nfc(lemma)).map(r=>({...JSON.parse(r.payload),target:JSON.parse(r.target)}))}};
}
export function mergeSources(sources){
 assert.ok(sources.length&&new Set(sources.map(s=>s.fingerprint)).size===sources.length);
 return {fingerprint:digest(sources.map(s=>s.fingerprint)),inventory:sources.flatMap(s=>s.inventory),close:()=>sources.forEach(s=>s.close()),*search(language,form,mode){
  const seen=new Set();for(const s of sources)for(const h of s.search(language,form,mode))if(!seen.has(h.lemma)){seen.add(h.lemma);yield h}
 },lookup(language,lemma){const byId=new Map();for(const s of sources)for(const r of s.lookup(language,lemma)){if(byId.has(r.id))assert.equal(stable(byId.get(r.id)),stable(r));byId.set(r.id,r)}return [...byId.values()]},
 neighbors(language,lemma){return sources.flatMap(s=>s.neighbors(language,lemma))}};
}
function observation(o,kind){
 const ns=[o.source,o.resource,o.revision,o.language],recordId=id("record",...ns,o.recordId);
 const r={id:recordId,source:o.source,revision:o.revision,kind,language:o.language,lemma:o.lemma,locator:o.locator,recordId,pos:o.pos??null,...noPermission};
 if(o.observationKind==="form_only")return {...r,formOnly:true,formTargets:o.formTargets};
 const lexemeId=id("lexeme",...ns,o.recordId,o.role),ss=o.senses??[],counts=new Map();
 for(const s of ss){const k=stable(s.nativeKey??s.locator);counts.set(k,(counts.get(k)??0)+1)}
 return {...r,lexemeId,senseIds:ss.map(s=>counts.get(stable(s.nativeKey??s.locator))===1?id("sense",lexemeId,s.nativeKey??s.locator):id("sense",lexemeId,s.nativeKey??s.locator,s.locator)),...(o.nativeLexemeKey?{nativeId:o.nativeLexemeKey}:{}),...(o.branchDescription?{branchDescription:o.branchDescription}:{}),...(o.definition?{definition:o.definition}:{} )};
}
async function ingestFrequency(writer,root,inventory){
 for(const language of LANGS)for(const category of CATEGORY_ORDER)for(const raw of LANGUAGE_SOURCES[language][category]??[]){
  const desc=normalizeLanguageSource(category,raw),path=join(root,language,desc.fileName),source=language+":"+desc.sourceId;
  if(!existsSync(path)){inventory.push({id:source,status:desc.optional?"unavailable_optional":"unavailable_required",reason:"file not present"});continue}
  const bytes=readFileSync(path),revision=createHash("sha256").update(bytes).digest("hex"),data=JSON.parse(bytes.toString("utf8"));
  assert.ok(data&&typeof data==="object"&&!Array.isArray(data),source);
  let rows=0,invalid=0;
  for(const [rank,entries] of Object.entries(data)){
   assert.ok(/^\d+$/.test(rank)&&entries&&typeof entries==="object"&&!Array.isArray(entries),source+" invalid rank record");
   for(const [lemma,ipm] of Object.entries(entries)){
    if(typeof ipm!=="number"||!Number.isFinite(ipm)||ipm<0||!lemma.trim()){invalid++;continue}
    const locator={rank,lemma,artifactSha256:revision};
    writer.add({id:digest([source,revision,rank,lemma]),source,revision,kind:"frequency",language,lemma,locator,category,ipm,frequencyScope:"source_lemma_unallocated",...noPermission});rows++;
   }
  }
  inventory.push({id:source,status:"verified_git_checkout",kind:"frequency",language,category,sha256:revision,gitBlob:gitBlob(bytes),bytes:bytes.length,records:rows,invalid});
 }
}
function ingestStage42(writer,path,inventory){
 const db=new DatabaseSync(path,{readOnly:true});try{
  const receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
  assert.equal(receipt.version,"stage42-corpus-index-v1");assert.equal(receipt.sourceLockSha256,createHash("sha256").update(readFileSync(new URL("../lexical-identity-stage-4.2/corpus-lock.json",import.meta.url))).digest("hex"));assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTest,false);
  const counts={};
  for(const r of db.prepare("SELECT source,physical,observation FROM observations ORDER BY source,physical").iterate()){
   const o=JSON.parse(typeof r.observation==="string"?r.observation:inflateRawSync(r.observation).toString("utf8"));
   const kind=o.source==="EtymDB"?"etymology":"dictionary";writer.add(observation(o,kind));counts[o.source]=(counts[o.source]??0)+1;
  }
  for(const [name,r] of Object.entries(receipt.sources)){
   if(r.status!=="verified"){inventory.push({id:"stage42:"+name,status:r.status});continue}
   inventory.push({id:"stage42:"+name,status:"verified",receipt:r,stage42Fingerprint:receipt.logicalObservationSHA256});
  }
  return counts;
 }finally{db.close()}
}
async function ingestJsonl(writer,path,inventory){
 // This adapter is for externally generated, source-locked observation
 // envelopes, never synthetic substitutes for unavailable raw sources.
 const manifest=JSON.parse(readFileSync(path+".manifest.json","utf8"));
 assert.equal(manifest.schema,"interal-stage45-verified-source-export/1");
 assert.equal(manifest.sha256,await sha(path));assert.equal(manifest.bytes,statSync(path).size);
 let count=0,edges=0;const input=createReadStream(path);const stream=path.endsWith(".gz")?input.pipe(createGunzip()):input;
 for await(const line of createInterface({input:stream,crlfDelay:Infinity})){
  const r=JSON.parse(line);
  if(r.kind==="relation"){writer.relate(r.relation);edges++}else{writer.add(r);count++}
 }
 assert.equal(count,manifest.records);assert.equal(edges,manifest.relations);
 inventory.push(...manifest.inventory);
}
export async function buildSource({output,frequencyRoot,stage42,external=[]}){
 const tmp=output+".partial";assert.ok(!existsSync(output)&&!existsSync(tmp));
 const writer=createWriter(tmp),inventory=[];
 try{
  if(frequencyRoot)await ingestFrequency(writer,frequencyRoot,inventory);
  if(stage42)ingestStage42(writer,stage42,inventory);
  for(const f of external)await ingestJsonl(writer,f,inventory);
  const receipt=writer.finish(inventory);renameSync(tmp,output);return receipt;
 }catch(e){try{writer.close()}catch{}unlinkSync(tmp);throw e}
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
 const options={external:[]};
 for(const a of process.argv.slice(2)){const i=a.indexOf("="),k=a.slice(0,i),v=a.slice(i+1);if(k==="external")options.external.push(v);else if(["output","frequencyRoot","stage42"].includes(k))options[k]=v;else throw Error("Unknown option "+k)}
 const result=await buildSource(options);console.log("stage45 source "+JSON.stringify(result));
}
