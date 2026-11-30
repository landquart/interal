import assert from "node:assert/strict";
import {readFileSync,writeFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {compileGraph,correspondencePacket,digest} from "./graph.mjs";
import {verifyGitBlob} from "../lexical-identity-stage-4.2/persistence.mjs";

const read=name=>readFileSync(new URL(name,import.meta.url));
const json=name=>JSON.parse(read(name));
const stage42Lock=json("../lexical-identity-stage-4.2/input-lock.json");
const devBytes=read("../experimental-stage-3.2/reviewed-cases.json");
const devSHA=verifyGitBlob(devBytes,stage42Lock.inputs.find(x=>x.path.endsWith("/reviewed-cases.json")).gitBlobSha);
const dev=new Map(JSON.parse(devBytes).rows.map(x=>[x.id,x]));
const rootVocabulary=json("../root-selection-stage-4.1/catalogue.json");
const graph=compileGraph(json("reviewed-graph.json"));
const controls=json("controls.json");
const snapshot=graph.snapshot();
const nodes=new Map(snapshot.nodes.map(n=>[n.id,n]));
const membership=new Map();
for (const e of snapshot.edges) {
  if (e.type==="normative_anchor") continue;
  for (const [from,to] of [[e.from,e.to],[e.to,e.from]]) {
    const connected=membership.get(from)??[];
    connected.push(to);
    membership.set(from,connected);
  }
}
function untyped(from,to){
  const stack=[from],seen=new Set(stack);
  while(stack.length){
    const n=stack.pop();
    if(n===to) return true;
    for(const next of membership.get(n)??[]) if(!seen.has(next)){seen.add(next);stack.push(next);}
  }
  return false;
}
const normalized=s=>s.toLowerCase().normalize("NFKD").replace(/\p{M}|[^\p{L}]/gu,"");
const rows=controls.paths.map(c=>{
  if(c.dev) {
    const row=dev.get(c.dev);
    assert.equal(row?.role,"development_diagnostic");
    assert.equal(row.language,c.language);
    assert.ok([nodes.get(c.from).form,nodes.get(c.to).form].some(f=>normalized(f)===normalized(row.lemma)));
  }
  const paths=graph.paths({from:c.from,to:c.to}).paths;
  const typed=paths.length>0;
  const form=normalized(nodes.get(c.from).form);
  const substring=form.length>0&&normalized(nodes.get(c.to).form).includes(form);
  if(c.expected===null) assert.equal(typed,false);
  if(Array.isArray(c.expected)&&c.expected.length) {
    assert.ok(paths.some(p=>JSON.stringify(p.steps)===JSON.stringify(c.expected)),c.id);
  }else assert.equal(typed,false,c.id);
  return {...c,predictions:{substring,untyped:untyped(c.from,c.to),typed},paths};
});
const analyses=controls.analyses.map(c=>{
  const stored=graph.analysis(c.node).find(a=>a.mode===c.mode);
  assert.equal(stored?.status,"proven");
  const spans=stored.segments.map(s=>[s.role,s.form,...(s.span??[null,null])]);
  assert.deepEqual(spans,c.spans);
  return {...c,exact:true};
});
const oracles=spawnSync("python3",["-B","-c",`
import json, sys
sys.path.insert(0,sys.argv[1])
from reference import binary
rows=json.load(sys.stdin)
result={}
for method in ('substring','untyped','typed'):
    tp=fp=fn=tn=0
    for row in rows:
        expected=row['expected']
        if expected is None:
            continue
        p=row['predictions'][method]
        if expected:
            tp+=int(p)
            fn+=int(not p)
        else:
            fp+=int(p)
            tn+=int(not p)
    result[method]=binary(tp,fp,fn,tn)
print(json.dumps(result))
`,new URL("../evaluation-stage-3.3",import.meta.url).pathname],{input:JSON.stringify(rows),encoding:"utf8"});
if(oracles.status!==0) throw Error(oracles.stderr||"Evaluation kernel failed");
const requested=[
  ["root:interal:ager:act","la-agere","en-act"],["root:interal:audir:hear","la-audire","en-audit"]
].map(([element,anchor,target])=>{
  assert.ok(rootVocabulary.entries.some(e=>e.rootId===element&&e.origin.form===nodes.get(anchor).form));
  const packet=correspondencePacket(graph,{element,anchor,target});
  assert.equal(packet.status,"requires_4_4");
  assert.equal(packet.establishesMembership,false);
  return packet;
});
const methods=["substring","untyped","typed"];
const categories={
  historical:rows.filter(r=>r.historical),
  directionContrasts:rows.filter(r=>r.direction),
  sourceUncertain:rows.filter(r=>r.expected===null),
  derivativeStems:rows.filter(r=>r.stem),
};
const result={schema:"interal-stage43-diagnostics/1",graphFingerprint:graph.fingerprint,
  developmentGitBlob:devSHA,controlsSHA256:digest(controls),rootInventorySHA256:digest(rootVocabulary),
  scope:"finite reviewed controls and earlier development examples; compares policies, no population generalization",
  metrics:JSON.parse(oracles.stdout),categoryPredictions:Object.fromEntries(Object.entries(categories).map(([name,items])=>
    [name,{controls:items.length,predicted:Object.fromEntries(methods.map(m=>[m,items.filter(x=>x.predictions[m]).length]))}])),
  rows,analyses,requested,productionChanged:false,independentTestUsed:false};
const serialized=JSON.stringify(result,null,2)+"\n";
const output=new URL("results.json",import.meta.url);
if(process.argv[2]==="--write") writeFileSync(output,serialized);
else assert.equal(readFileSync(output,"utf8"),serialized);
console.log(JSON.stringify({metrics:result.metrics,categoryPredictions:result.categoryPredictions}));
