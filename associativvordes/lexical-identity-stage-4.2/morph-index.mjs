import {DatabaseSync} from "node:sqlite";
import {createReadStream,readFileSync,mkdirSync,renameSync,rmSync,existsSync,realpathSync} from "node:fs";
import {createGunzip} from "node:zlib";
import {createHash} from "node:crypto";
import {dirname,resolve,relative,isAbsolute,sep} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {adaptMorphology,normalize,stable,id,build} from "./identity.mjs";
const hash=()=>createHash("sha256");
async function digest(file){const h=hash();for await(const b of createReadStream(file))h.update(b);return h.digest("hex")}
async function *records(file){const decoder=new TextDecoder("utf-8",{fatal:true});let carry="";for await(const b of createReadStream(file).pipe(createGunzip())){carry+=decoder.decode(b,{stream:true});let i;while((i=carry.indexOf("\n"))>=0){const line=carry.slice(0,i);carry=carry.slice(i+1);if(!line)throw Error("blank import record");yield JSON.parse(line)}}carry+=decoder.decode();if(carry.trim())throw Error("unterminated import record")}
const assertEqual=(a,b,msg)=>{if(a!==b)throw Error(msg+": "+a+" vs "+b)};
const root=new URL("../../",import.meta.url);
export async function makeMorphIndex({snapshot,receipt,partition,output,repo=process.cwd()}){
 const plan=JSON.parse(readFileSync(new URL("data/morphology-evidence/sources/BUILD-PARTITIONS.json",root),"utf8"));
 const part=plan.partitions.find(p=>p.name===partition);if(!part)throw Error("unknown partition");
 const manifestPath=resolve(snapshot,"manifest.json"),manifest=JSON.parse(readFileSync(manifestPath,"utf8"));
 const original=JSON.parse(readFileSync(new URL("audit/associative-external-preparation/import-validation/"+partition.replace(/-v[\d.]+$/,"")+"-manifest.json",root),"utf8"));
 const checked=JSON.parse(readFileSync(receipt,"utf8")),audit=checked.partitions?.find(p=>p.name===partition);
 if(checked.status!=="PASS"||checked.scope!==partition||!audit?.matches_published_reports||audit.manifest_sha256!==await digest(manifestPath)||manifest.establishes_membership!==false)throw Error("independent source verification receipt required");
 assertEqual(manifest.source_lock_sha256,await digest(fileURLToPath(new URL("data/morphology-evidence/sources/"+part.lock,root))),"partition lock");
 assertEqual(stable(manifest.reports),stable(original.reports),"published source counts");
 const input=resolve(snapshot,"records.ndjson.gz");assertEqual(await digest(input),manifest.outputs["records.ndjson.gz"],"record checksum");
 const out=resolve(output),repoPath=realpathSync(repo),rel=relative(repoPath,out);if(!rel||(!rel.startsWith(".."+sep)&&rel!==".."&&!isAbsolute(rel)))throw Error("output inside checkout");
 mkdirSync(dirname(out),{recursive:true});if(existsSync(out))throw Error("immutable output exists");const tmp=out+".partial-"+process.pid;if(existsSync(tmp))throw Error("partial output exists");
 let db=new DatabaseSync(tmp),closed=false;
 try{
 db.exec("PRAGMA journal_mode=DELETE;PRAGMA synchronous=NORMAL;PRAGMA cache_size=-32768;PRAGMA temp_store=FILE;CREATE TABLE records(record_id TEXT PRIMARY KEY,artifact TEXT,physical INTEGER,raw TEXT,UNIQUE(artifact,physical));CREATE TABLE observations(observation_id TEXT PRIMARY KEY,record_id TEXT,role TEXT,existing_lexeme_id TEXT,language TEXT,canonical TEXT,UNIQUE(record_id,role));CREATE TABLE lookup(language TEXT,key TEXT,observation_id TEXT,kind TEXT,PRIMARY KEY(language,key,observation_id,kind)) WITHOUT ROWID;CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);BEGIN");
 const putRecord=db.prepare("INSERT INTO records VALUES(?,?,?,?)"),putObs=db.prepare("INSERT INTO observations VALUES(?,?,?,?,?,?)"),putKey=db.prepare("INSERT INTO lookup VALUES(?,?,?,?)");
 const summary={partition,sourceLockSHA256:manifest.source_lock_sha256,sourceManifestSHA256:await digest(manifestPath),recordsSHA256:manifest.outputs["records.ndjson.gz"],records:0,lexicalObservations:0,inflections:0,claims:0,byLanguage:{},productionChanged:false,independentTest:false};
 const logical=hash();
 for await(const row of records(input)){
  const b=row.body;if(!b?.raw_locator||typeof row.id!=="string")throw Error("invalid record");
  const raw=stable(row);putRecord.run(row.id,b.artifact,b.raw_locator.line,raw);summary.records++;summary.claims+=b.normalized.claims.length;summary.inflections+=+(b.normalized.inflection!=null);
  const projected=adaptMorphology(row);for(const o of projected){const n=normalize(o.language,o.lemma),oid=id("observation",o.source,o.resource,o.revision,o.language,o.recordId,o.role);putObs.run(oid,row.id,o.role,o.existingLexemeId,o.language,n.canonical);summary.lexicalObservations++;
   const lang=summary.byLanguage[o.language]??={lexicalObservations:0,formClaims:0};lang.lexicalObservations++;
   for(const k of n.keys)putKey.run(o.language,k,oid,"lemma");
   for(const f of o.forms??[]){lang.formClaims++;for(const k of normalize(o.language,f.form).keys)putKey.run(o.language,k,oid,"source_form_claim")}
   logical.update(stable([oid,o.existingLexemeId,n.canonical,o.nativeLexemeKey,o.forms??[]])+"\n");
  }
 }
 for(const [key,field] of [["records","accepted"],["claims","claims"],["inflections","inflections"]])assertEqual(summary[key],manifest.reports.reduce((n,r)=>n+r[field],0),key);
 db.exec("CREATE INDEX observation_record ON observations(record_id);CREATE INDEX observation_native ON observations(existing_lexeme_id);");
 summary.existingLexemeIds=db.prepare("SELECT count(DISTINCT existing_lexeme_id) n FROM observations").get().n;summary.lookupRows=db.prepare("SELECT count(*) n FROM lookup").get().n;summary.logicalProjectionSHA256=logical.digest("hex");
 db.prepare("INSERT INTO metadata VALUES('receipt',?)").run(stable(summary));db.exec("COMMIT");assertEqual(db.prepare("PRAGMA quick_check").get().quick_check,"ok","SQLite integrity");db.close();closed=true;renameSync(tmp,out);return summary;
 }catch(e){if(!closed)db.close();rmSync(tmp,{force:true});rmSync(tmp+"-journal",{force:true});throw e}
}
export function lookupMorphObservations(path,language,word){const db=new DatabaseSync(path,{readOnly:true});try{
 const n=normalize(language,word),q=db.prepare("SELECT DISTINCT r.record_id,r.raw FROM lookup l JOIN observations o ON l.observation_id=o.observation_id JOIN records r ON o.record_id=r.record_id WHERE l.language=? AND l.key=? ORDER BY r.record_id"),found=new Map();
 for(const k of n.keys)for(const r of q.iterate(language,k))found.set(r.record_id,JSON.parse(r.raw));
 return [...found.entries()].sort((a,b)=>a[0]<b[0]?-1:1).flatMap(([,r])=>adaptMorphology(r));
 }finally{db.close()}}
export function lookupMorph(path,language,word){const registry=build(lookupMorphObservations(path,language,word));return {snapshot:registry.snapshot(),lemmatization:registry.lemmatize(language,word)}}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){const [action,...args]=process.argv.slice(2);if(action==="build"){const opt=Object.fromEntries(args.map(x=>{const i=x.indexOf("=");if(i<1)throw Error("expected key=value");return [x.slice(0,i),x.slice(i+1)]}));console.log(JSON.stringify(await makeMorphIndex(opt),null,2))}else if(action==="lookup")console.log(JSON.stringify(lookupMorph(...args),null,2));else throw Error("build or lookup required")}
