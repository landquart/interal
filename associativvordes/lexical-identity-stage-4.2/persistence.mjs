import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,mkdirSync,renameSync,mkdtempSync,rmSync,existsSync,realpathSync} from "node:fs";
import {resolve,relative,join,isAbsolute} from "node:path";
import {build,stable} from "./identity.mjs";
export const sha256=x=>createHash("sha256").update(x).digest("hex");
export function verifyGitBlob(bytes,expected){const actual=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");if(actual!==expected)throw Error("input blob mismatch");return actual;}
export function verifyArtifact(bytes,expected){if(sha256(bytes)!==expected)throw Error("artifact SHA256 mismatch");return bytes;}
export function migrationAudit(registry,legacyIds){const mapped=[],unmapped=[],ambiguous=[];for(const old of [...new Set(legacyIds)].sort()){const ids=registry.resolveLegacy(old);if(!ids.length)unmapped.push(old);else {mapped.push({old,ids});if(ids.length>1)ambiguous.push(old)}}return {mapped,unmapped,ambiguous,productionChanged:false}}
export function cacheSnapshot(output,repo,observations,decisions=[],heads=[],legacyIds=[],reviewedRelations=[]){
 mkdirSync(output,{recursive:true});const root=realpathSync(output),checkout=realpathSync(repo),rel=relative(checkout,root);if(rel===""||(!rel.startsWith(".."+(process.platform==="win32"?"\\":"/"))&&rel!==".."&&!isAbsolute(rel)))throw Error("cache inside checkout");
 const sorted=xs=>xs.map(stable).sort();const code=sha256(readFileSync(new URL("identity.mjs",import.meta.url)));const adapter=sha256(readFileSync(new URL("adapters.mjs",import.meta.url)));const storage=sha256(readFileSync(new URL("persistence.mjs",import.meta.url)));
 const buildId=sha256(stable({code,adapter,storage,runtime:process.versions.node,unicode:process.versions.unicode,observations:sorted(observations),decisions:sorted(decisions),heads:sorted(heads),reviewedRelations:sorted(reviewedRelations),legacyIds:[...legacyIds].sort()}));
 const target=join(root,buildId);
 function verify(){const manifest=JSON.parse(readFileSync(join(target,"manifest.json"),"utf8"));if(manifest.buildId!==buildId)throw Error("wrong snapshot");for(const f of ["snapshot.json","migration.json"]){if(sha256(readFileSync(join(target,f)))!==manifest.files[f])throw Error("cache corrupt "+f)}return {buildId,target,reused:true}}
 if(existsSync(target))return verify();
 const registry=build(observations,decisions,heads,reviewedRelations),snapshot=stable(registry.snapshot()),migration=stable(migrationAudit(registry,legacyIds));const tmp=mkdtempSync(join(root,".partial-"));
 try{writeFileSync(join(tmp,"snapshot.json"),snapshot,{flag:"wx"});writeFileSync(join(tmp,"migration.json"),migration,{flag:"wx"});writeFileSync(join(tmp,"manifest.json"),stable({buildId,files:{"snapshot.json":sha256(snapshot),"migration.json":sha256(migration)},productionChanged:false}),{flag:"wx"});try{renameSync(tmp,target)}catch(e){if(existsSync(target))return verify();throw e}return {buildId,target,reused:false}}finally{rmSync(tmp,{recursive:true,force:true})}
}
