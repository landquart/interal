import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync,renameSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {findRootMatch} from "../js/root-matcher.js";
import {verifyGitBlob} from "../lexical-identity-stage-4.2/persistence.mjs";
import {CONTROL_LANGUAGES,createRegistry} from "./registry.mjs";
import {approximateLimit} from "./search.mjs";

const read=name=>readFileSync(new URL(name,import.meta.url));
const json=name=>JSON.parse(read(name));
const lock=json("input-lock.json");
for(const input of lock.inputs) {
  const blob=read("../../"+input.path);
  assert.equal(createHash("sha256").update(blob).digest("hex"),input.sha256,input.path);
}
const reviews=json("review-data.json");
const controls=json("controls.json");
const devFile=read("../experimental-stage-3.2/reviewed-cases.json");
const stage42=json("../lexical-identity-stage-4.2/input-lock.json");
const devDigest=verifyGitBlob(devFile,stage42.inputs.find(x=>x.path.endsWith("/reviewed-cases.json")).gitBlobSha);
const dev=new Map(JSON.parse(devFile).rows.map(r=>[r.id,r]));
const registry=createRegistry(reviews,json("../historical-analysis-stage-4.3/reviewed-graph.json"));
const raw=new Map(reviews.rows.map(r=>[r.id,r]));
assert.equal(raw.size,controls.cases.length);
assert.equal(new Set(controls.cases.map(c=>c.id)).size,controls.cases.length);

const sameSpan=(a,b)=>!!a&&!!b&&a[0]===b[0]&&a[1]===b[1];
const records=controls.cases.map(c=>{
  const row=raw.get(c.id);
  if(c.developmentId) {
    const item=dev.get(c.developmentId);
    assert.equal(item?.role,"development_diagnostic");
    assert.equal(item.language,row.language);
    assert.equal(item.lemma,row.lemma);
  }
  const result=registry.get(row);
  const formal=registry.discover(row).formal;
  const baseline=findRootMatch(row.lemma,result.normativeForm,row.language);
  const localized=result.checks.localizable;
  return {id:c.id,language:row.language,element:result.elementId,kind:result.kind,lemma:row.lemma,
    senseId:row.senseId,nationalForm:row.nationalForm,surface:result.surface,classes:c.classes,expected:c.expected,
    developmentId:c.developmentId??null,status:result.status,reason:result.reason,
    checks:result.checks,reviewSpan:c.span??null,span:result.span,
    historicalPaths:result.historical?.route.paths??[], paradigmRelationIds:result.paradigm.map(e=>e.id), evidenceIds:result.evidence.map(e=>e.id),
    predictions:{legacy:Boolean(baseline),formal:formal.length>0,morphology:localized,
      historical:Boolean(result.historical?.route.paths.length),hybrid:result.status==="confirmed"},
    location:{legacy:baseline?[baseline.index,baseline.index+[...baseline.fragment].length]:null,
      formal:formal.some(f=>sameSpan(f.span,c.span)),morphology:localized&&sameSpan(result.span,c.span),
      hybrid:result.status==="confirmed"&&sameSpan(result.span,c.span)}};
});
const oracle=spawnSync("python3",["-B","-c",`
import json, sys
sys.path.insert(0,sys.argv[1])
from reference import approx_limit, binary
d=json.load(sys.stdin)
assert d['limits']==[approx_limit(n) for n in range(len(d['limits']))]
methods=('legacy','formal','morphology','historical','hybrid')
def scores(rows):
    known=[r for r in rows if r['expected'] is not None]
    out={}
    for method in methods:
        tp,fp,fn,tn=[sum((r['expected']=='confirmed')==e and r['predictions'][method]==p
                         for r in known) for e,p in [(True,True),(False,True),(True,False),(False,False)]]
        metrics=binary(tp,fp,fn,tn)
        positive=[r for r in known if r['expected']=='confirmed']
        lost=[r for r in known if r['expected']=='deformed']
        metrics['localization']=(None if method=='historical' else
            {'exact':sum((r['location']['legacy']==r['reviewSpan']) if method=='legacy' else r['location'][method]
                         for r in positive),'referenceSpans':len(positive)})
        metrics['deformedAccepted']={'count':sum(r['predictions'][method] for r in lost),'denominator':len(lost)}
        out[method]=metrics
    return {'labeled':len(known),'unknown':len(rows)-len(known),'methods':out}
records=d['records']
print(json.dumps({'overall':scores(records),
                  'byLanguage':{l:scores([r for r in records if r['language']==l]) for l in d['languages']},
                  'byClass':{k:scores([r for r in records if k in r['classes']])
                             for k in sorted({k for r in records for k in r['classes']})}}))
`,fileURLToPath(new URL("../evaluation-stage-3.3/",import.meta.url))],
{input:JSON.stringify({records,limits:Array.from({length:65},(_,i)=>approximateLimit(i)),
  languages:CONTROL_LANGUAGES}),encoding:"utf8"});
if(oracle.status!==0) throw Error(oracle.stderr||"Stage 3.3 reference calculation failed");
const result={schema:"interal-national-correspondence-diagnostics/1",controlsVersion:controls.version,
  reviewVersion:reviews.version,baselineCommit:lock.productionBaselineCommit,inputLockDigest:digest(lock),
  controlDigest:digest(controls),developmentDigest:devDigest,
  graphFingerprint:registry.graphFingerprint,registryFingerprint:registry.registryFingerprint,
  scope:"development_only",
  coverage:{allomorphInventory:"unknown",caseFrame:"fixed_documentary_diagnostics",heldOutRead:false,
    expectedDistinctReviewedForms:new Set(records.filter(r=>r.expected==="confirmed").map(r=>r.element+"|"+r.nationalForm)).size,
    acceptedDistinctReviewedForms:new Set(records.filter(r=>r.expected==="confirmed"&&r.predictions.hybrid).map(r=>r.element+"|"+r.nationalForm)).size},
  ...JSON.parse(oracle.stdout),records};
const statusRows=Object.fromEntries(Object.entries(registry.snapshot()).map(([k,v])=>[k,
  v.map(r=>({id:r.id,language:r.language,lemma:r.lemma,senseId:r.senseId,normativeForm:r.normativeForm,
    nationalForm:r.nationalForm,surface:r.surface,span:r.span,status:r.status,reason:r.reason,
    checks:r.checks,historicalRelationIds:r.historical?.relations.map(e=>e.id)??[]}))]));
for(const [file,value] of [["results.json",result],["status-registry.json",{schema:"interal-national-correspondence-registry/1",
  registryFingerprint:registry.registryFingerprint,...statusRows}]]) {
  const path=fileURLToPath(new URL(file,import.meta.url));
  const contents=JSON.stringify(value,null,2)+"\n";
  if(process.argv.includes("--write")) {
    const temp=path+"."+process.pid+".tmp";
    writeFileSync(temp,contents,{flag:"wx"});
    renameSync(temp,path);
  } else assert.equal(readFileSync(path,"utf8"),contents,`Replay changed ${file}`);
}
for(const [name,m] of Object.entries(result.overall.methods)){
  console.log(name,JSON.stringify({TP:m.TP,FP:m.FP,FN:m.FN,TN:m.TN,precision:m.precision,
    recall:m.recall,localization:m.localization,deformed:m.deformedAccepted}));
}
