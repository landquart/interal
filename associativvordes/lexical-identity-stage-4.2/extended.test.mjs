import assert from "node:assert/strict";
import {mkdtempSync,rmSync,readFileSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {DatabaseSync} from "node:sqlite";
import {deflateRawSync} from "node:zlib";
import {build,stable} from "./identity.mjs";
import {wiktextract,etymdb,vasmer} from "./adapters.mjs";
import {lookupObservations} from "./stream-index.mjs";
import {cacheSnapshot,migrationAudit,verifyArtifact,sha256,verifyGitBlob} from "./persistence.mjs";
const lock={revision:"fixture-only",sha256:"0".repeat(64)};
const a=wiktextract({word:"Bank",lang_code:"de",pos:"noun",senses:[{glosses:["fixture one"]},{glosses:["fixture two"]}],forms:[{form:"Banken",tags:["plural"]}]},lock,1);
const b=wiktextract({word:"Bank",lang_code:"de",pos:"noun",senses:[{glosses:["fixture other"]}]},lock,2);
const e=etymdb(["42","de","A","Bank","fixture"],lock,3),v=vasmer({word:"лук",pages:"fixture",origin:"fixture",forms:"fixture"},lock,4);
const obs=[{...a,existingLemmaId:"legacy-bank"}, {...b,existingLemmaId:"legacy-bank"},e,v],r=build(obs),s=r.snapshot();
assert.equal(s.lexemes.length,4);assert.equal(s.senses.length,4);assert.equal(s.observations.find(x=>x.senseIds.length===2).senseId,null);
assert.equal(r.candidates("de","Bank").length,3);assert.equal(r.lemmatize("de","Banken").status,"unresolved");
assert.equal(r.suggest(s.lexemes.find(x=>x.language==="de").id).length,2);
assert.equal(migrationAudit(r,["legacy-bank","missing"]).unmapped[0],"missing");assert.equal(migrationAudit(r,["legacy-bank"]).ambiguous.length,1);
const x=s.observations.find(x=>x.senseIds.length===2);const h={type:"head",id:"fixture",reviewer:"fixture",rationale:"fixture",lexemeId:x.lexemeId,senseId:x.senseIds[0],headId:"fake",headForm:"bank",headVersion:1,relationId:"fixture",relationType:"attested_base",evidenceIds:[x.evidenceId]};
assert.throws(()=>build(obs,[h]),/existing reusable head/);
assert.throws(()=>build(obs,[{...h,type:"same_lexeme",a:x.lexemeId,b:s.observations.find(y=>y.lexemeId!==x.lexemeId&&s.lexemes.find(z=>z.id===y.lexemeId).language==="de").lexemeId}]),/evidence scope/);
assert.throws(()=>verifyArtifact(Buffer.from("fixture"),"0".repeat(64)),/mismatch/);
assert.equal(verifyArtifact(Buffer.from("fixture"),sha256(Buffer.from("fixture"))).toString(),"fixture");
assert.throws(()=>verifyGitBlob(Buffer.from("fixture"),"0".repeat(40)),/mismatch/);
const root=mkdtempSync(join(tmpdir(),"stage42-"));try{const first=cacheSnapshot(root,process.cwd(),obs,[],[],["legacy-bank"]);const second=cacheSnapshot(root,process.cwd(),[...obs].reverse(),[],[],["legacy-bank"]);assert.equal(first.buildId,second.buildId);assert.equal(second.reused,true);writeFileSync(join(first.target,"snapshot.json"),"corrupt");assert.throws(()=>cacheSnapshot(root,process.cwd(),obs,[],[],["legacy-bank"]),/cache corrupt/)}finally{rmSync(root,{recursive:true,force:true})}
const article=wiktextract({word:"Bank",lang_code:"de",pos:"noun",senses:[{glosses:["берег"]}]},{...lock,definitionLanguage:"ru"},7);
assert.equal(build([article]).snapshot().senses[0].definitionLanguage,"ru");
const disk=mkdtempSync(join(tmpdir(),"stage42-codec-"));
try{
  const path=join(disk,"observation.sqlite"), db=new DatabaseSync(path);
  try{
    db.exec("CREATE TABLE observations(source,physical,observation);CREATE TABLE lookup(language,key,source,physical)");
    const insert=db.prepare("INSERT INTO observations VALUES(?,?,?)"), index=db.prepare("INSERT INTO lookup VALUES('de','bank',?,?)");
    insert.run(article.source,7,deflateRawSync(stable(article),{level:1}));index.run(article.source,7);
    insert.run(e.source,3,stable(e));index.run(e.source,3);
  }finally{db.close()}
  assert.deepEqual(lookupObservations(path,"de","Bank"),[e,article]);
}finally{rmSync(disk,{recursive:true,force:true})}
console.log("stage 4.2 adapters, existing head scope and cache: passed");
