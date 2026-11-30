import {DatabaseSync} from "node:sqlite";
import {createReadStream,existsSync,readFileSync,writeFileSync,renameSync,mkdirSync,rmSync,statSync,realpathSync} from "node:fs";
import {createHash} from "node:crypto";
import {createGunzip,deflateRawSync,inflateRawSync} from "node:zlib";
import {createInterface} from "node:readline";
import {spawn} from "node:child_process";
import {dirname,resolve,relative,isAbsolute,sep} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {normalize,build,stable,id} from "./identity.mjs";
import {wiktextract,etymdb,vasmer} from "./adapters.mjs";
const lock=JSON.parse(readFileSync(new URL("corpus-lock.json",import.meta.url),"utf8"));
const LANGS=["de","en","es","fr","it","ru"];
const hash=()=>createHash("sha256");
async function fileDigest(file){const h=hash();for await(const chunk of createReadStream(file))h.update(chunk);return h.digest("hex")}
async function checked(root,source,name){const path=resolve(root,name),d=lock[source].files[name];if(statSync(path).size!==d.bytes||await fileDigest(path)!==d.sha256)throw Error("source lock mismatch: "+path);return {path,revision:lock[source].revision,sha256:d.sha256,definitionLanguage:lock[source].definitionLanguage??null}}
async function *lines(file,compressed=false){let s=createReadStream(file);if(compressed)s=s.pipe(createGunzip());const decoder=new TextDecoder("utf-8",{fatal:true});let n=0,carry="";for await(const chunk of s){carry+=decoder.decode(chunk,{stream:true});let i;while((i=carry.indexOf("\n"))>=0){const line=carry.slice(0,i);carry=carry.slice(i+1);yield [++n,line.endsWith("\r")?line.slice(0,-1):line]}}carry+=decoder.decode();if(carry.length)yield [++n,carry.endsWith("\r")?carry.slice(0,-1):carry]}
async function *tsv(file){const p=spawn("python3",[fileURLToPath(new URL("etymdb_rows.py",import.meta.url)),file],{stdio:["ignore","pipe","inherit"]});let failure=null;const done=new Promise(res=>{p.once("error",e=>{failure=e;res()});p.once("close",c=>{if(c!==0)failure=Error("EtymDB parser exit "+c);res()})});try{for await(const line of createInterface({input:p.stdout,crlfDelay:Infinity})){const r=JSON.parse(line);yield [r.ordinal,r.row,r.lineEnd]}await done;if(failure)throw failure}finally{if(p.exitCode===null)p.kill()}}
function emptyCounts(){return Object.fromEntries(LANGS.map(l=>[l,0]))}
function sameCounts(a,b){if(stable(a)!==stable(b))throw Error("language count mismatch "+stable(a)+" vs "+stable(b))}
function assertEqual(a,b,msg){if(a!==b)throw Error(msg+": "+a+" vs "+b)}
export async function makeIndex({etymdbRoot=null,vasmerRoot=null,wiktextractRoot=null,output,repo=process.cwd()}){
 if(!etymdbRoot&&!vasmerRoot&&!wiktextractRoot)throw Error("at least one exact source required");
 output=resolve(output);const base=realpathSync(repo);const rel=relative(base,output);if(rel===""||(!rel.startsWith(".."+sep)&&rel!==".."&&!isAbsolute(rel)))throw Error("output inside repository");
 mkdirSync(dirname(output),{recursive:true});if(existsSync(output))throw Error("immutable target exists");
 const tmp=output+".partial-"+process.pid;if(existsSync(tmp))throw Error("partial target exists");
 const report={version:"stage42-corpus-index-v1",wiktextractObservationEncoding:"deflate-raw",sourceLockSha256:await fileDigest(fileURLToPath(new URL("corpus-lock.json",import.meta.url))),sources:{},productionChanged:false,independentTest:false};
 const db=new DatabaseSync(tmp);let closed=false;
 try{
 db.exec("PRAGMA journal_mode=DELETE;PRAGMA synchronous=NORMAL;PRAGMA cache_size=-32768;PRAGMA temp_store=FILE;CREATE TABLE observations(source TEXT,physical INTEGER,language TEXT,canonical TEXT,native_key TEXT,observation BLOB,PRIMARY KEY(source,physical));CREATE TABLE lookup(language TEXT,key TEXT,source TEXT,physical INTEGER,PRIMARY KEY(language,key,source,physical)) WITHOUT ROWID;CREATE TABLE native_values(native_id TEXT PRIMARY KEY,language TEXT,physical INTEGER,raw TEXT) WITHOUT ROWID;CREATE TABLE group_records(group_id TEXT PRIMARY KEY,physical INTEGER,raw TEXT);CREATE TABLE parent_groups(group_id TEXT,parent TEXT,slot INTEGER,PRIMARY KEY(group_id,slot));CREATE TABLE relations(physical INTEGER PRIMARY KEY,kind TEXT,child TEXT,parent TEXT);CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);BEGIN");
 const insert=db.prepare("INSERT INTO observations VALUES(?,?,?,?,?,?)"),lookup=db.prepare("INSERT INTO lookup VALUES(?,?,?,?)"),native=db.prepare("INSERT INTO native_values VALUES(?,?,?,?)"),groupRecord=db.prepare("INSERT INTO group_records VALUES(?,?,?)"),group=db.prepare("INSERT INTO parent_groups VALUES(?,?,?)"),relation=db.prepare("INSERT INTO relations VALUES(?,?,?,?)");
 const logical=hash();let indexed=0;
 function add(o,n){const norm=normalize(o.language,o.lemma);const raw=stable(o);insert.run(o.source,n,o.language,norm.canonical,o.nativeLexemeKey==null?null:stable(o.nativeLexemeKey),o.source==="Wiktextract"?deflateRawSync(raw,{level:1}):raw);for(const key of norm.keys)lookup.run(o.language,key,o.source,n);logical.update(raw+"\n");indexed++}
 if(etymdbRoot){const values=await checked(etymdbRoot,"etymdb","etymdb_values.csv"),groups=await checked(etymdbRoot,"etymdb","etymdb_links_index.csv"),rels=await checked(etymdbRoot,"etymdb","etymdb_links_info.csv");const counts=emptyCounts();let physical=0,groupRows=0,relationRows=0,emptyGroups=0;
 for await(const [n,r,lineEnd] of tsv(values.path)){if(r.length<5)throw Error("bad value line "+n);native.run(r[0],r[1],n,stable(r));physical++;const o=etymdb(r,values,n);if(o){o.locator.lineEnd=lineEnd;counts[o.language]++;add(o,n)}}
 for await(const [n,[g,...ps]] of tsv(groups.path)){if(!g)throw Error("bad parent group "+n);groupRecord.run(g,n,stable([g,...ps]));if(!ps.length)emptyGroups++;for(let i=0;i<ps.length;i++)group.run(g,ps[i],i);groupRows++}
 for await(const [n,r] of tsv(rels.path)){if(r.length!==3)throw Error("bad relation "+n);relation.run(n,...r);relationRows++}
 assertEqual(physical,lock.etymdb.expectedValues,"EtymDB values");assertEqual(groupRows,lock.etymdb.expectedGroups,"EtymDB parent groups");assertEqual(relationRows,lock.etymdb.expectedRelations,"EtymDB relations");sameCounts(counts,lock.etymdb.expectedControl);
 const checks={unknownChildren:db.prepare("SELECT count(*) n FROM relations r LEFT JOIN native_values v ON r.child=v.native_id WHERE v.native_id IS NULL").get().n,unknownSimpleParents:db.prepare("SELECT count(*) n FROM relations r LEFT JOIN native_values v ON r.parent=v.native_id WHERE substr(r.parent,1,1)<>'-' AND v.native_id IS NULL").get().n,unknownGroupedParents:db.prepare("SELECT count(*) n FROM relations r WHERE substr(r.parent,1,1)='-' AND NOT EXISTS(SELECT 1 FROM group_records g WHERE g.group_id=r.parent)").get().n,unknownGroupMembers:db.prepare("SELECT count(*) n FROM parent_groups g LEFT JOIN native_values v ON g.parent=v.native_id WHERE v.native_id IS NULL").get().n};for(const [k,v] of Object.entries(checks))assertEqual(v,0,k);
 report.sources.etymdb={status:"verified",physical,groupRows,emptyGroups,relationRows,counts,checks};}else report.sources.etymdb={status:"unavailable"};
 if(vasmerRoot){const a=await checked(vasmerRoot,"vasmer","articles.csv"),counts=emptyCounts();const p=spawn("python3",[fileURLToPath(new URL("vasmer_rows.py",import.meta.url)),a.path],{stdio:["ignore","pipe","inherit"]});const done=new Promise((res,rej)=>{p.once("error",rej);p.once("close",c=>c===0?res():rej(Error("Vasmer parser exit "+c)))});let physical=0;for await(const line of createInterface({input:p.stdout,crlfDelay:Infinity})){const r=JSON.parse(line),o=vasmer(r.row,a,r.number);o.locator.lineEnd=r.lineEnd;add(o,r.number);counts.ru++;physical++}await done;assertEqual(physical,lock.vasmer.expectedArticles,"Vasmer articles");report.sources.vasmer={status:"verified",physical,counts}}else report.sources.vasmer={status:"unavailable"};
 if(wiktextractRoot){const a=await checked(wiktextractRoot,"wiktextract","raw-wiktextract-data.jsonl.gz"),counts=emptyCounts();let physical=0,redirectsOrOther=0;for await(const [n,line] of lines(a.path,true)){physical++;const row=JSON.parse(line),o=wiktextract(row,a,n);if(o){add(o,n);counts[o.language]++}else redirectsOrOther++}assertEqual(physical,lock.wiktextract.expectedPhysical,"Wiktextract physical lines");sameCounts(counts,lock.wiktextract.expectedControl);report.sources.wiktextract={status:"verified",physical,counts,redirectsOrOther}}else report.sources.wiktextract={status:"unavailable"};
 db.exec("CREATE INDEX relations_child ON relations(child);CREATE INDEX relations_parent ON relations(parent);CREATE INDEX group_parent ON parent_groups(parent);");report.indexedObservations=indexed;report.logicalObservationSHA256=logical.digest("hex");report.lookupRows=db.prepare("SELECT count(*) n FROM lookup").get().n;report.ambiguousCanonicalGroups=db.prepare("SELECT language,count(*) n FROM (SELECT language,canonical FROM observations GROUP BY language,canonical HAVING count(*)>1) GROUP BY language ORDER BY language").all();report.codeSHA256=Object.fromEntries(await Promise.all(["stream-index.mjs","identity.mjs","adapters.mjs","vasmer_rows.py","etymdb_rows.py"].map(async f=>[f,await fileDigest(fileURLToPath(new URL(f,import.meta.url)))])));report.runtime={node:process.version,unicode:process.versions.unicode};db.prepare("INSERT INTO metadata VALUES('receipt',?)").run(stable(report));db.exec("COMMIT");assertEqual(db.prepare("PRAGMA quick_check").get().quick_check,"ok","SQLite integrity");db.close();closed=true;renameSync(tmp,output);return report;
 }catch(e){if(!closed)db.close();rmSync(tmp,{force:true});rmSync(tmp+"-journal",{force:true});throw e}
}
export function decodeObservation(value){
 return JSON.parse(typeof value==="string"?value:inflateRawSync(value).toString("utf8"));
}
export function lookupObservations(path,language,word){const db=new DatabaseSync(path,{readOnly:true});try{const keys=normalize(language,word).keys;const stmt=db.prepare("SELECT o.observation FROM lookup l JOIN observations o ON l.source=o.source AND l.physical=o.physical WHERE l.language=? AND l.key=? ORDER BY l.source,l.physical");const obs=new Map();for(const key of keys)for(const r of stmt.iterate(language,key)){const o=decodeObservation(r.observation);obs.set(stable([o.source,o.resource,o.revision,o.recordId,o.role]),o)}return [...obs.entries()].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0).map(x=>x[1])}finally{db.close()}}
export function lookupIndex(path,language,word){return build(lookupObservations(path,language,word)).snapshot()}
export function etymologicalRelations(path,nativeId){
 const db=new DatabaseSync(path,{readOnly:true});try{
 const receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
 if(receipt.sources.etymdb.status!=="verified")return {status:"unavailable",claims:[]};
 const value=db.prepare("SELECT native_id,language,physical,raw FROM native_values WHERE native_id=?"),one=value.get(nativeId);
 if(!one)return {status:"unknown_native_id",claims:[]};
 const loc=(name,line)=>({revision:lock.etymdb.revision,artifactSha256:lock.etymdb.files[name].sha256,line});
 const node=n=>{const x=value.get(n);if(!x)throw Error("missing locked endpoint "+n);return {nativeId:x.native_id,language:x.language,raw:JSON.parse(x.raw),locator:loc("etymdb_values.csv",x.physical)}};
 const q=db.prepare("SELECT physical,kind,child,parent FROM relations WHERE child=? OR parent=? UNION SELECT r.physical,r.kind,r.child,r.parent FROM parent_groups g JOIN relations r ON r.parent=g.group_id WHERE g.parent=? ORDER BY physical");
 const gp=db.prepare("SELECT physical,raw FROM group_records WHERE group_id=?");
 const members=db.prepare("SELECT parent FROM parent_groups WHERE group_id=? ORDER BY slot");
 const claims=q.all(nativeId,nativeId,nativeId).map(r=>{const grouped=r.parent.startsWith("-"),g=grouped?gp.get(r.parent):null;if(grouped&&!g)throw Error("missing locked parent group");return {type:r.kind,child:node(r.child),parents:(grouped?members.all(r.parent).map(x=>x.parent):[r.parent]).map(node),group:grouped?{nativeId:r.parent,raw:JSON.parse(g.raw),locator:loc("etymdb_links_index.csv",g.physical)}:null,locator:loc("etymdb_links_info.csv",r.physical),source:"EtymDB",lineage:"Wiktionary",status:"source_claim",direction:"as_published_child_parent",establishesIdentity:false,establishesMembership:false}});
 return {status:"source_claims",entry:node(nativeId),claims};
 }finally{db.close()}
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
 const [action,...args]=process.argv.slice(2);if(action==="build"){const opt=Object.fromEntries(args.map(x=>{const i=x.indexOf("=");if(i<1)throw Error("expected key=value");return [x.slice(0,i),x.slice(i+1)]}));const r=await makeIndex(opt);console.log(JSON.stringify(r,null,2))}else if(action==="lookup")console.log(JSON.stringify(lookupIndex(...args),null,2));else throw Error("build or lookup required");
}
