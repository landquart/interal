// Disk-backed full formal retrieval. All source rows are retained by word ID
// in the immutable external DB. This is a raw-space diagnostic, not membership.
import {DatabaseSync} from "node:sqlite";
import {readFileSync,writeFileSync,renameSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {performance} from "node:perf_hooks";
import assert from "node:assert/strict";
import {blocks,compileMatcher,letters,approximateLimit} from "./matcher.mjs";
const [sourcePath,planPath,outPath]=process.argv.slice(2),src=new DatabaseSync(sourcePath,{readOnly:true}),receipt=JSON.parse(src.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value),planBytes=readFileSync(planPath),plan=JSON.parse(planBytes),sha=b=>createHash("sha256").update(b).digest("hex"),langs=["en","de","fr","es","it","ru"];
assert.ok(["interal-stage45-external-source-db/1","interal-stage45-morphology-db/1"].includes(receipt.schema));assert.equal(receipt.independentTestUsed,false);assert.equal(receipt.productionChanged,false);
assert.ok(!existsSync(outPath)&&!existsSync(outPath+".partial"));const db=new DatabaseSync(outPath+".partial"),start=performance.now();
db.exec("PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;PRAGMA cache_size=-32768;CREATE TABLE paths(element TEXT,word_id INTEGER,language TEXT,lemma TEXT,mode TEXT,seed TEXT,channel TEXT,origin TEXT,hits TEXT,PRIMARY KEY(element,word_id,mode,seed,channel,origin)) WITHOUT ROWID;CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT)");
const insert=db.prepare("INSERT OR IGNORE INTO paths VALUES(?,?,?,?,?,?,?,?,?)"),summaries=[];
for(const p of plan.plans){const t=performance.now(),keys=[];
 for(const language of langs){keys.push({language,form:p.form,mode:"exact",channel:"exact_formal",origin:"normative"});if(approximateLimit(letters(p.form).length)!==null)keys.push({language,form:p.form,mode:"approximate",channel:"approximate_formal",origin:"normative"})}
 for(const k of p.keys??[])keys.push({...k,mode:"exact"});
 const states=new Map();for(const k of keys){const id=JSON.stringify([k.language,k.form,k.mode]);const arr=states.get(id)??[];arr.push(k);states.set(id,arr)}
 let scanned=0,matched=0;db.exec("BEGIN");
 for(const origins of states.values()){
  const k=origins[0],matcher=compileMatcher(k.form,k.language,k.mode),b=blocks(k.form,k.language,k.mode),where=b.map(()=>"instr(search_key,?)>0").join(" OR ")+" OR instr(lemma,'Σ')>0";
  for(const w of src.prepare("SELECT id,lemma FROM words WHERE language=? AND ("+where+") ORDER BY lemma").iterate(k.language,...b)){
   scanned++;const hits=matcher(w.lemma);if(!hits.length)continue;matched++;
   for(const o of origins)insert.run(p.elementId,w.id,k.language,w.lemma,k.mode,k.form,o.channel,JSON.stringify(o.origin),JSON.stringify(hits));
  }
 }
 db.exec("COMMIT");const byLang=db.prepare("SELECT language,count(DISTINCT word_id) words FROM paths WHERE element=? GROUP BY language").all(p.elementId),byChannel=db.prepare("SELECT channel,count(DISTINCT word_id) words FROM paths WHERE element=? GROUP BY channel").all(p.elementId),candidateWords=db.prepare("SELECT count(DISTINCT word_id) n FROM paths WHERE element=?").get(p.elementId).n;
 const row={elementId:p.elementId,states:states.size,scannedByPrefilter:scanned,matchingStateWordPairs:matched,candidateWords,byLang,byChannel,elapsedMs:Math.round(performance.now()-t)};summaries.push(row);console.log(JSON.stringify(row));
}
const lookup=db.prepare("SELECT DISTINCT channel FROM paths WHERE element=? AND language=? AND lemma=? ORDER BY channel");
const reference=plan.reference.map(r=>({...r,channels:lookup.all(r.elementId,r.language,r.lemma.normalize("NFC")).map(x=>x.channel)}));
const result={schema:"interal-stage45-raw-space-diagnostic/1",sourceFingerprint:receipt.fingerprint,sourceWords:receipt.words,inventory:receipt.inventory.map(r=>r.id),planSHA256:sha(planBytes),scope:"complete finite raw source word inventory, formal and documented key channels only; no membership inference",plans:plan.plans.length,states:summaries.reduce((n,r)=>n+r.states,0),candidateWords:summaries.reduce((n,r)=>n+r.candidateWords,0),pathCount:db.prepare("SELECT count(*) n FROM paths").get().n,reference,referenceCount:reference.length,retrieved:reference.filter(r=>r.channels.length).length,baselineExact:reference.filter(r=>r.channels.includes("exact_formal")).length,baselineFormal:reference.filter(r=>r.channels.some(c=>c==="exact_formal"||c==="approximate_formal")).length,results:summaries,elapsedMs:Math.round(performance.now()-start),productionChanged:false,independentTestUsed:false};
db.prepare("INSERT INTO metadata VALUES('receipt',?)").run(JSON.stringify(result));assert.equal(db.prepare("PRAGMA quick_check").get().quick_check,"ok");db.close();src.close();renameSync(outPath+".partial",outPath);writeFileSync(outPath+".receipt.json",JSON.stringify(result,null,2)+"\n",{flag:"wx"});console.log("raw summary "+JSON.stringify({...result,reference:undefined,results:undefined}));
