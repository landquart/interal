// Real reruns of the 4.9 discovery engine with seed channels disabled.
// Frequency and reviewed membership inputs are held fixed, not re-labelled.
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {join,resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash,randomUUID} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {collectInputs,readJson,local} from '../integration-stage-4.9/inputs.mjs';
import {discoverDiagnosticFamilies} from '../integration-stage-4.9/discovery.mjs';
import {auditIndex,partitionIndex} from '../integration-stage-4.9/index.mjs';
import {lexicalKey} from '../integration-stage-4.9/policy.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';
import {scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {atomic,score,compare} from './experiment.mjs';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'../..');
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
const scenarios=[
  {id:'all_seeds',graph:true,proposal:true},
  {id:'no_graph_seed',graph:false,proposal:true},
  {id:'no_model_proposal_seed',graph:true,proposal:false},
  {id:'neither_seed',graph:false,proposal:false}
];
function checked(snapshot,stage,fingerprint){
  const e=read(join(snapshot,stage+'.json'));
  assert.equal(e.input,fingerprint);assert.equal(e.stage,stage);
  assert.equal(e.sha256,digest(e.payload));return e.payload;
}
export function lookupDiscovery(discovery){
  const candidates=new Map();
  for(const f of discovery.families) for(const c of f.candidates){
    const key=lexicalKey(f.elementId,c.language,c.lemma);
    assert.ok(!candidates.has(key),'duplicate lexical bucket');
    candidates.set(key,c);
  }
  return candidates;
}
function coverage(review,discovery){
  const found=lookupDiscovery(discovery);
  return Object.fromEntries(review.cases.map(item=>{
    const row=found.get(lexicalKey(item.query.elementId,item.language,item.lemma));
    return [item.id,{carrier:!!row,exact:!!row?.scopes.some(q=>scopeKey(q)===scopeKey(item.query))}];
  }));
}
function stableIds(index,kind){return index[kind].map(r=>r.id).sort();}
function verifyPreserved(before,after){
  for(const kind of ['working','frequencyPending','deferred','excluded'])
    assert.deepEqual(stableIds(before,kind),stableIds(after,kind),'scientific decision lost: '+kind);
  assert.deepEqual(before.modelRegistry,after.modelRegistry);
}
async function main(){
  assert.equal(process.argv.length,4,'usage: discovery-ablation.mjs SNAPSHOT REGISTRY');
  const snapshot=resolve(process.argv[2]),out=resolve(process.argv[3]);
  const lock=read(join(snapshot,'source-lock.json')),fingerprint=digest(lock);
  const knownBase='9877499f3fd2255b31f3e043ab38628c67919dac';
  const git=(...args)=>execFileSync('git',args,{cwd:root,encoding:'utf8'}).trim();
  const head=git('rev-parse','HEAD');
  assert.equal(git('status','--porcelain','--untracked-files=no'),'');
  assert.equal(git('diff','--name-only',knownBase,head,'--','associativvordes/integration-stage-4.9','associativvordes/experimental-stage-3.2','associativvordes/discovery-stage-4.5'),'');
  // Full lock binds the source inputs of the baseline. This includes raw files.
  const baseline=checked(snapshot,'experimental-index',fingerprint);
  const baselineDiscovery=checked(snapshot,'family-discovery',fingerprint);
  const modelSearch=checked(snapshot,'model-search',fingerprint);
  const frequency=checked(snapshot,'frequency',fingerprint);
  const modelRegistry=checked(snapshot,'model-registry',fingerprint);
  const inputs=await collectInputs();
  const {plans,linguistic,classifier,bindings,review}=inputs;
  const proposals=await readJson(local('../discovery-stage-4.5/model-cache.json'));
  assert.equal(review.cases.length,93);
  assert.equal(lock.associationReviews.length,0,'only original no-review baseline supported');
  const spec={schema:'interal-stage51-discovery-ablation/1',head,base:knownBase,
    split:'development_diagnostic',sourceFingerprint:fingerprint,
    baselineIndex:baseline.fingerprint,baselineFile:sha(join(snapshot,'experimental-index.json')),
    implementation:sha(fileURLToPath(import.meta.url)),scenarios};
  const id=digest(spec),folder=join(out,id);
  atomic(join(folder,'registration.json'),{id,spec});
  const resultRows=review.cases.map(r=>({id:r.id,family:r.familyId,language:r.language,classes:r.classes,
    reference:r.reference,evidence:[],predictions:{},exact:{}}));
  const results={},performance=[];
  for(const scenario of scenarios){
    const start=process.hrtime.bigint();
    const discovery=discoverDiagnosticFamilies({plans,rows:linguistic,classifier,
      bindings:scenario.graph?bindings:[],modelSearch,proposals:scenario.proposal?proposals:[]});
    // Ablate seed channels only, so the exact same source inventory and review inputs remain.
    assert.equal(discovery.sourceFingerprint,baselineDiscovery.sourceFingerprint);
    if(scenario.id==='all_seeds') assert.deepEqual(discovery,baselineDiscovery);
    const index=partitionIndex({plans,frequency,discovery,modelRegistry,
      sourceFingerprint:scenario.id==='all_seeds'?fingerprint:digest([fingerprint,scenario])});
    if(scenario.id==='all_seeds') assert.deepEqual(index,baseline);
    verifyPreserved(baseline,index);
    const audit=auditIndex(index,{sources:lock.approvedSources});
    const cov=coverage(review,discovery);
    for(const row of resultRows){
      row.predictions[scenario.id]=cov[row.id].carrier?'positive':'unknown';
      row.exact[scenario.id]=cov[row.id].exact;
    }
    const baseKeys=lookupDiscovery(baselineDiscovery),newKeys=lookupDiscovery(discovery);
    const delta={lost:[...baseKeys.keys()].filter(k=>!newKeys.has(k)).sort(),
      gained:[...newKeys.keys()].filter(k=>!baseKeys.has(k)).sort()};
    const artifact={scenario,sourceFingerprint:discovery.sourceFingerprint,discovery,index,audit,delta};
    atomic(join(folder,scenario.id+'.json'),artifact);
    results[scenario.id]={audit,indexFingerprint:index.fingerprint,discoveryCandidates:newKeys.size,
      lostBuckets:delta.lost.length,gainedBuckets:delta.gained.length,
      artifactSHA256:sha(join(folder,scenario.id+'.json'))};
    performance.push({id:scenario.id,ms:Number(process.hrtime.bigint()-start)/1e6,maxRSSKiB:process.resourceUsage().maxRSS});
  }
  const metrics=Object.fromEntries(scenarios.map(({id})=>[id,{...score(resultRows,id,'candidate'),
    exactPositive:resultRows.filter(r=>r.reference==='confirmed'&&r.exact[id]).length}]));
  const report={id,scope:'seed-channel ablation with fixed source inventory and fixed reviewed membership/frequency/model inputs',
    metrics,comparisons:scenarios.slice(1).map(s=>compare(resultRows,'all_seeds',s.id,'candidate')),
    results,rows:resultRows,independentTestUsed:false,absoluteRecall:null,
    rollback:{snapshotFingerprint:baseline.fingerprint,selection:'retain baseline; no release pointer written'},
    decision:'diagnostic_only'};
  atomic(join(folder,'report.json'),report);
  atomic(join(folder,'performance-'+randomUUID()+'.json'),performance);
  atomic(join(folder,'manifest.json'),{id,reportSHA256:sha(join(folder,'report.json')),
    artifacts:results,independentTestUsed:false});
  console.log(JSON.stringify({id,folder,metrics,results},null,2));
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)) await main();
