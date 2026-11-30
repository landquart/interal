import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {resolve} from "node:path";
import {candidateView,collectCandidates,observationUnion} from "./federated.mjs";
import {normalize,stable} from "./identity.mjs";
import {sha256,verifyGitBlob} from "./persistence.mjs";

const methods = ["formal","context","dictionary","hybrid"];
const modes = ["etymdbVasmer","withWiktextract","allConfigured"];
const languages = ["de","en","es","fr","it","ru"];
const evidencePath = "associativvordes/experimental-stage-3.2/reviewed-cases.json";

function loadDevelopment() {
  const lock = JSON.parse(readFileSync(new URL("input-lock.json",import.meta.url),"utf8"));
  const bytes = readFileSync(new URL("../../"+evidencePath,import.meta.url));
  const inputGitBlobSha = verifyGitBlob(bytes,lock.inputs.find(x=>x.path===evidencePath).gitBlobSha);
  const document = JSON.parse(bytes);
  if (document.rows.some(row=>row.role!=="development_diagnostic")) throw Error("nondevelopment row");
  return {...document,inputGitBlobSha};
}

function sourceReceipt(status) {
  const {id,status:state,reason,receipt:r} = status;
  if (!r) return {id,status:state,...(reason ? {reason} : {})};
  if (r.sources) return {id,status:state,sourceLockSha256:r.sourceLockSha256,
    logicalObservationSHA256:r.logicalObservationSHA256,sources:r.sources};
  return {id,status:state,partition:r.partition,language:r.language??null,
    logicalObservationSHA256:r.logicalProjectionSHA256??null,
    recordsSHA256:r.recordsSHA256??null,sourceArtifacts:r.artifacts??null};
}

function summarizes(view,language,word) {
  const {snapshot,ranks,senseRanks} = view;
  const canonical = normalize(language,word).canonical;
  const approved = snapshot.heads.length + Object.values(snapshot.decisions??{}).length;
  if (approved || Object.values(ranks).flat().some(r=>r.establishesIdentity||r.establishesMembership)) {
    throw Error("retrieval replay created a decision");
  }
  return {
    observations:snapshot.observations.length,
    lexicalCandidates:ranks.hybrid.length,
    exactCanonical:snapshot.lemmas.some(l=>l.language===language&&l.canonical===canonical),
    senseSlots:senseRanks.hybrid.length,
    top:Object.fromEntries(methods.map(m=>[m,ranks[m].filter(r=>r.rank===1).length])),
    senseTop:Object.fromEntries(methods.map(m=>[m,senseRanks[m].filter(r=>r.rank===1).length])),
    fingerprint:createHash("sha256").update(stable([snapshot.observations.map(o=>o.id),ranks,senseRanks])).digest("hex")
  };
}

function totals(rows,mode) {
  const values = rows.map(row=>row.modes[mode]);
  const sum = selector=>values.reduce((n,row)=>n+selector(row),0);
  return {
    cases:rows.length,
    casesWithCandidates:sum(row=>Number(row.lexicalCandidates>0)),
    casesWithExactCanonical:sum(row=>Number(row.exactCanonical)),
    casesWithSenseSlots:sum(row=>Number(row.senseSlots>0)),
    observations:sum(row=>row.observations),
    lexicalCandidates:sum(row=>row.lexicalCandidates),
    senseSlots:sum(row=>row.senseSlots),
    topTies:Object.fromEntries(methods.map(m=>[m,sum(row=>Number(row.top[m]>1))])),
    senseTopTies:Object.fromEntries(methods.map(m=>[m,sum(row=>Number(row.senseTop[m]>1))]))
  };
}

function verifyReadings(controls,observations,sourceSHA256) {
  const slots = observations.filter(o=>o.source==="Wiktextract")
    .flatMap(o=>o.senses.map(s=>({line:o.locator.line,slot:s.locator,sha:o.locator.artifactSha256})));
  const report = {compatible:0,incompatible:0,uncertain:0};
  const expected = Object.values(controls).reduce((n,slots)=>n+Object.keys(slots).length,0);
  if (slots.length !== expected) throw Error("Wiktextract control reading count changed");
  for (const {line,slot,sha} of slots) {
    const verdict = controls[line]?.[slot]?.[0];
    if (sha!==sourceSHA256 || !Object.hasOwn(report,verdict)) throw Error("Wiktextract control locator changed");
    report[verdict]++;
  }
  return report;
}

export async function replay(config) {
  const document = loadDevelopment(), reports = [], inventory = new Map();
  const controls = JSON.parse(readFileSync(new URL("wiktextract-reading-controls.json",import.meta.url)));
  const readingReview = {};
  for (const row of document.rows) {
    const {language,lemma:word} = row;
    const context = {
      pos:row.pos,definition:row.sense,definitionLanguage:"en",branch:row.etymological_path,
      branchLanguage:"etymological-notation",
      lineage:row.evidence.map(id=>document.sources[id]?.dependency_group).filter(Boolean)
    };
    const data = await collectCandidates(config,language,word);
    if (Object.hasOwn(controls.rows,row.id)) {
      readingReview[row.id] = verifyReadings(controls.rows[row.id],data.observations,controls.sourceSHA256);
    }
    for (const source of data.sourceStatus) {
      if (source.status === "not_applicable") continue;
      const compact = sourceReceipt(source), previous = inventory.get(source.id);
      if (previous && stable(previous)!==stable(compact)) throw Error("source varied during replay");
      inventory.set(source.id,compact);
    }
    const subsets = {
      etymdbVasmer:data.observations.filter(o=>["EtymDB","Vasmer"].includes(o.source)),
      withWiktextract:data.observations.filter(o=>["EtymDB","Vasmer","Wiktextract"].includes(o.source)),
      allConfigured:observationUnion([data.observations]),
    };
    reports.push({id:row.id,language,modes:Object.fromEntries(modes.map(mode=>[
      mode,summarizes(candidateView({...data,observations:subsets[mode]},language,word,context),language,word)
    ]))});
  }
  if (Object.keys(readingReview).length !== Object.keys(controls.rows).length) {
    throw Error("Wiktextract control query missing");
  }
  const sources = [...inventory.values()].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
  const corpus = sources.filter(source=>source.sources);
  const expectedLock = sha256(readFileSync(new URL("corpus-lock.json",import.meta.url)));
  if (corpus.some(source=>source.sourceLockSha256!==expectedLock)) throw Error("source lock differs from replay");
  for (const name of ["etymdb","vasmer","wiktextract"]) {
    if (!corpus.some(source=>source.sources[name]?.status==="verified")) throw Error("missing verified source: "+name);
  }
  const summary = Object.fromEntries(modes.map(mode=>[mode,{
    total:totals(reports,mode),
    byLanguage:Object.fromEntries(languages.map(l=>[l,totals(reports.filter(row=>row.language===l),mode)]))
  }]));
  return {
    schema:"stage42-federated-development/1",
    scope:"stage 3.2 development diagnostics only",
    inputGitBlobSha:document.inputGitBlobSha,
    sources,summary,rows:reports,readingReview:{version:controls.version,scope:controls.scope,rows:readingReview},
    confirmedIdentities:0,confirmedMemberships:0,semanticAccuracy:null,
    independentTestUsed:false,productionChanged:false
  };
}

if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url) {
  const [config] = process.argv.slice(2);
  if (!config) throw Error("source configuration JSON path required");
  console.log(JSON.stringify(await replay(JSON.parse(readFileSync(config,"utf8")))));
}
