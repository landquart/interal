import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,existsSync,renameSync} from "node:fs";
import {join,resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {compileMatcher,approximateLimit,letters} from "./matcher.mjs";
const sha=b=>createHash("sha256").update(b).digest("hex");
const blob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const stable=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(stable).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";
const key=(l,w)=>stable([l,w.normalize("NFC")]);
const noPermission={establishesMembership:false,establishesCorrespondence:false};
export function parseCorpus(bytes,source){
 const text=new TextDecoder("utf-8",{fatal:true}).decode(bytes),rows=[],sentences=new Set();let sent=null,tokenRows=0,multiwordRows=0,emptyNodes=0,noLemma=0,punctuation=0;
 for(const [i,line] of text.split("\n").entries()){
  if(line.startsWith("# sent_id = ")){sent=line.slice(12).trim();assert.ok(sent&&!sentences.has(sent));sentences.add(sent);continue}
  if(!line||line.startsWith("#"))continue;
  const f=line.split("\t");assert.equal(f.length,10,source.id+":"+Number(i+1));
  assert.ok(sent,"token without sentence ID");
  if(/^\d+-\d+$/.test(f[0])){multiwordRows++;continue}
  if(/^\d+\.\d+$/.test(f[0])){emptyNodes++;continue}
  assert.ok(/^\d+$/.test(f[0]));tokenRows++;
  if(f[3]==="PUNCT"||f[3]==="SYM"){punctuation++;continue}
  if(f[2]==="_"||!f[2].trim()){noLemma++;continue}
  rows.push({language:source.language,lemma:f[2].normalize("NFC"),surface:f[1].normalize("NFC"),upos:f[3],source:source.id,revision:source.revision,locator:{line:i+1,sentId:sent,tokenId:f[0],rawSHA256:sha(Buffer.from(line,"utf8")),artifactGitBlob:source.gitBlob},...noPermission});
 }
 return {rows,counts:{sentences:sentences.size,tokenRows,multiwordRows,emptyNodes,noLemma,punctuation,lexicalTokenRows:rows.length}};
}
export function searchCorpus(source,parsed,plans,models){
 const inventory=new Map();
 for(const r of parsed.rows){const k=key(r.language,r.lemma),v=inventory.get(k)??[];v.push(r);inventory.set(k,v)}
 const candidates=[];
 for(const p of plans){
  const keys=[{form:p.form,mode:"exact",channel:"exact_formal",origin:"normative"}];
  if(approximateLimit(letters(p.form).length)!==null)keys.push({form:p.form,mode:"approximate",channel:"approximate_formal",origin:"normative"});
  for(const k of p.keys??[])if(k.language===source.language)keys.push({...k,mode:"exact"});
  const grouped=new Map();
  for(const k of keys){const k0=stable([k.form,k.mode]),v=grouped.get(k0)??[];v.push(k);grouped.set(k0,v)}
  for(const records of inventory.values()){
   const lemma=records[0].lemma,forms=[...new Set(records.map(r=>r.surface))],paths=[];
   for(const origins of grouped.values()){
    const k=origins[0],matcher=compileMatcher(k.form,source.language,k.mode),lemmaHits=matcher(lemma);
    if(lemmaHits.length)for(const o of origins)paths.push({field:"lemma",channel:o.channel,seed:k.form,origin:o.origin,hits:lemmaHits});
    for(const surface of forms){if(surface===lemma)continue;const hits=matcher(surface);if(hits.length)for(const o of origins)paths.push({field:"surface",surface,channel:o.channel,seed:k.form,origin:o.origin,hits})}
   }
   if(paths.length)candidates.push({elementId:p.elementId,language:source.language,lemma,paths,observations:records,status:"corpus_candidate_requires_lexical_and_membership_review",...noPermission});
  }
 }
 const modelChecks=models.filter(m=>m.language===source.language).flatMap(m=>m.proposals.map(lemma=>({elementId:m.elementId,language:m.language,lemma,observations:inventory.get(key(m.language,lemma))??[],...noPermission})));
 return {words:inventory.size,candidates,modelChecks};
}
export function run(root,planPath,modelPath,outPath){
 const lock=JSON.parse(readFileSync(new URL("corpus-lock.json",import.meta.url))),planBytes=readFileSync(planPath),modelBytes=readFileSync(modelPath),plan=JSON.parse(planBytes),models=JSON.parse(modelBytes),results=[],checks=[],inventory=[];
 assert.equal(lock.sources.length,6);assert.equal(new Set(lock.sources.map(s=>s.language)).size,6);
 for(const s of lock.sources){
  const b=readFileSync(join(root,s.language,s.path)),license=readFileSync(join(root,s.language,s.licensePath));
  assert.equal(b.length,s.bytes);assert.equal(blob(b),s.gitBlob);assert.equal(license.length,s.licenseBytes);assert.equal(blob(license),s.licenseGitBlob);
  const parsed=parseCorpus(b,s);assert.equal(parsed.counts.sentences,1000);
  const r=searchCorpus(s,parsed,plan.plans,models);results.push(...r.candidates);checks.push(...r.modelChecks);
  inventory.push({...s,sha256:sha(b),licenseSHA256:sha(license),counts:parsed.counts,distinctLemmas:r.words,candidateWords:r.candidates.length});
 }
 assert.equal(checks.length,models.reduce((n,m)=>n+m.proposals.length,0));
 const out={schema:"interal-stage45-context-corpus/1",scope:lock.scope,planSHA256:sha(planBytes),modelCacheSHA256:sha(modelBytes),inventory,
  candidateWords:results.length,tokenObservations:results.reduce((n,r)=>n+r.observations.length,0),modelChecks:checks,modelAttested:checks.filter(c=>c.observations.length).length,
  candidates:results,productionChanged:false,independentTestUsed:false,automaticallyPromoted:0};
 const content=JSON.stringify(out,null,2)+"\n",tmp=outPath+".partial";assert.ok(!existsSync(outPath)&&!existsSync(tmp));writeFileSync(tmp,content,{flag:"wx"});renameSync(tmp,outPath);
 console.log("stage45 context corpus "+JSON.stringify({inventory,candidateWords:out.candidateWords,tokenObservations:out.tokenObservations,modelAttested:out.modelAttested,reportSHA256:sha(content)}));
 return out;
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url)run(...process.argv.slice(2));
