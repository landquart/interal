import assert from "node:assert/strict";
import {createReadStream,readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {createGunzip,gunzipSync} from "node:zlib";
import {createInterface} from "node:readline";
import {join} from "node:path";
import {build,id,normalize} from "./identity.mjs";
import {wiktextract} from "./adapters.mjs";
import {candidateView} from "./federated.mjs";
import {sha256,verifyGitBlob} from "./persistence.mjs";

const read = name => readFileSync(new URL(name,import.meta.url));
const [archive,legacyDir] = process.argv.slice(2);
if (!archive || !legacyDir) throw Error("Expected pinned Wiktextract archive and V6 generated-directory path");
const reviewBytes = read("manual-cross-source-review.json");
const study = JSON.parse(reviewBytes);
const lock = JSON.parse(read("corpus-lock.json")).wiktextract;
const pinned = lock.files["raw-wiktextract-data.jsonl.gz"];
const inputHash = createHash("sha256");
let size = 0;
for await (const chunk of createReadStream(archive)) {
  inputHash.update(chunk);
  size += chunk.length;
}
assert.equal(size,pinned.bytes);
assert.equal(inputHash.digest("hex"),pinned.sha256);
const developmentBytes = read("../experimental-stage-3.2/reviewed-cases.json");
const inputLock = JSON.parse(read("input-lock.json"));
const developmentSHA = verifyGitBlob(developmentBytes,inputLock.inputs.find(x=>x.path.endsWith("/reviewed-cases.json")).gitBlobSha);
const dev = new Map(JSON.parse(developmentBytes).rows.map(row=>[row.id,row]));
const requiredLines = new Set(study.cases.flatMap(row=>row.entries.map(entry=>entry.line)));
const articles = new Map();
const stream = createReadStream(archive).pipe(createGunzip());
let line = 0;
for await (const raw of createInterface({input:stream,crlfDelay:Infinity})) {
  if (!requiredLines.has(++line)) continue;
  const article = wiktextract(JSON.parse(raw),{...pinned,revision:lock.revision,definitionLanguage:lock.definitionLanguage},line);
  assert.ok(article&&article.observationKind==="lexical_candidate");
  articles.set(line,{article,rawSHA256:sha256(raw)});
}
assert.equal(line,lock.expectedPhysical);
assert.equal(articles.size,requiredLines.size);

const legacy = JSON.parse(read("legacy-lock.json"));
function readLegacy(name) {
  const key = "generated/"+name+".json.gz";
  const bytes = readFileSync(join(legacyDir,name+".json.gz"));
  assert.equal(bytes.length,legacy.files[key].bytes);
  verifyGitBlob(bytes,legacy.files[key].gitBlobSha);
  return JSON.parse(gunzipSync(bytes));
}
const heads = new Map(readLegacy("heads").map(row=>[row.id,row]));
const links = readLegacy("lemma-head-links");
const methods = ["formal","context","dictionary","hybrid"];
const total = labels => Object.fromEntries(["same","different","unresolved"].map(label=>[label,labels.filter(x=>x===label).length]));
const keyFor = o => id("observation",o.source,o.resource,o.revision,o.language,o.recordId,o.role);
const rows = study.cases.map(row=>{
  const d = dev.get(row.development);
  assert.equal(d?.role,"development_diagnostic");
  assert.equal(d.language,row.language);
  assert.equal(d.lemma,row.lemma);
  const query = normalize(row.language,row.lemma);
  const {dictionary} = row;
  const source = {
    recordId:row.id,role:"article-reading",source:dictionary.name,resource:dictionary.url,revision:"consulted:"+study.reviewedOn,
    language:row.language,original:row.lemma,lemma:row.lemma,pos:row.pos,
    nativeLexemeKey:row.lemma,sourceIdentified:true,raw:dictionary,locator:dictionary.locator,
    senses:[{locator:"target",definition:dictionary.definition,definitionLanguage:row.language}]
  };
  const observations = row.entries.map(e=>{
    const {article:o} = articles.get(e.line);
    assert.equal(o.language,row.language);
    assert.ok(normalize(o.language,o.lemma).keys.some(key=>query.keys.includes(key)));
    assert.equal(o.senses.length,e.senses.length);
    return o;
  });
  const base = build([source,...observations]);
  const snap = base.snapshot();
  const obs = new Map(snap.observations.map(o=>[o.id,o]));
  const anchor = obs.get(keyFor(source));
  const decisions = [], cases = [];
  for (const [index,e] of row.entries.entries()) {
    const w = obs.get(keyFor(observations[index]));
    const review = (kind,verdict,a,b,why,suffix) => {
      const decisionId = `${row.id}:${e.line}:${kind}${suffix}`;
      if (verdict!=="unresolved") decisions.push({id:decisionId,type:verdict+"_"+kind,a,b,reviewer:"Codex manual source review",rationale:why,evidenceIds:[anchor.evidenceId,w.evidenceId]});
      const compare = kind==="lexeme"?base.compareLexemes:base.compareSenses;
      return {a,b,expected:verdict,before:compare(a,b).status,decisionId:verdict==="unresolved"?null:decisionId};
    };
    cases.push({line:e.line,rawSHA256:articles.get(e.line).rawSHA256,
      lexeme:review("lexeme",e.lexeme,anchor.lexemeId,w.lexemeId,e.why,""),
      senses:e.senses.map(([label,why],i)=>review("sense",label,anchor.senseIds[0],w.senseIds[i],why,":"+i))});
  }
  const reviewed = build([source,...observations],decisions);
  for (const e of cases) {
    e.lexeme.after=reviewed.compareLexemes(e.lexeme.a,e.lexeme.b).status;
    assert.equal(e.lexeme.after,e.lexeme.expected);
    for (const s of e.senses) {
      s.after=reviewed.compareSenses(s.a,s.b).status;
      assert.equal(s.after,s.expected);
    }
  }
  const {senseRanks} = candidateView({observations},row.language,row.lemma,{
    pos:row.pos,definition:dictionary.definition,definitionLanguage:row.language
  });
  const labels = new Map(cases.flatMap(e=>e.senses.map(s=>[s.b,s.expected])));
  assert.equal(senseRanks.hybrid.length,labels.size);
  const topRanks = Object.fromEntries(methods.map(method=>[method,total(senseRanks[method].filter(item=>item.rank===1).map(item=>labels.get(item.id)))]));
  const archivedHeadLinks = links.filter(l=>l.language===row.language&&normalize(l.language,l.word).exact===query.exact).map(l=>{
    const h=heads.get(l.head_id);
    assert.ok(h);
    return {legacyLemmaId:l.lemma_id,headId:h.id,kind:h.identity_kind,version:h.version,sense:h.sense};
  });
  // Reviewing two dictionary records does not construct a reviewed morphology or head relation.
  assert.equal(reviewed.snapshot().heads.length,0);
  return {id:row.id,language:row.language,development:row.development,cases,topRanks,archivedHeadLinks,newHeadStatus:"unresolved"};
});
const lexicalPairs = rows.flatMap(row=>row.cases.map(e=>e.lexeme));
const sensePairs = rows.flatMap(row=>row.cases.flatMap(e=>e.senses));
console.log(JSON.stringify({
  schema:"stage42-manual-cross-source-result/1",reviewSHA256:sha256(reviewBytes),archiveSHA256:pinned.sha256,
  developmentGitBlobSHA1:developmentSHA,legacyHeadSnapshot:legacy.commit,
  reviewedLanguages:new Set(rows.map(r=>r.language)).size,reviewedAnchors:rows.length,
  lexemes:{manual:total(lexicalPairs.map(p=>p.expected)),before:total(lexicalPairs.map(p=>p.before)),after:total(lexicalPairs.map(p=>p.after))},
  senses:{manual:total(sensePairs.map(p=>p.expected)),before:total(sensePairs.map(p=>p.before)),after:total(sensePairs.map(p=>p.after))},
  compatibleAtRankOne:Object.fromEntries(methods.map(method=>[method,{
    eligibleAnchors:rows.filter(row=>row.cases.some(e=>e.senses.some(s=>s.expected==="same"))).length,
    any:rows.filter(row=>row.topRanks[method].same>0).length,
    uniquely:rows.filter(row=>row.topRanks[method].same===1&&row.topRanks[method].different===0&&row.topRanks[method].unresolved===0).length
  }])),
  rows,productionChanged:false,independentTestUsed:false
},null,2));
