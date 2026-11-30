import { readFileSync, mkdirSync, writeFileSync, linkSync, unlinkSync, existsSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash, randomUUID } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const base = '9877499f3fd2255b31f3e043ab38628c67919dac';
const read = p => JSON.parse(readFileSync(p, 'utf8'));
const hash = b => createHash('sha256').update(b).digest('hex');
const json = x => JSON.stringify(x, null, 2) + '\n';
const digest = x => hash(json(x));
const fileHash = p => hash(readFileSync(p));
const run = (cmd, args) => execFileSync(cmd, args, {cwd:root, encoding:'utf8', maxBuffer:64*1024*1024});
const rel = p => join(root, p);
const paths = {
  reviewed: 'associativvordes/experimental-stage-3.2/reviewed-cases.json',
  metadata: 'associativvordes/national-correspondence-stage-4.4/documentary-annotations.json',
  baseline: 'audit/associative-index-stage-4.9/summary.json',
  protocol: 'associativvordes/evaluation-stage-3.3/PROTOCOL.md',
  lock: 'audit/associative-index-stage-4.9/source-lock.json',
  registry: 'associativvordes/experiments-stage-5.1/hypotheses.json'
};
export function atomic(path, value) {
  mkdirSync(dirname(path), {recursive:true});
  const data = json(value), tmp = path + '.' + randomUUID() + '.partial';
  try {
    writeFileSync(tmp, data, {flag:'wx'});
    try { linkSync(tmp, path); } catch (e) {
      if(e.code !== 'EEXIST' || readFileSync(path,'utf8') !== data) throw e;
    }
  } finally { if(existsSync(tmp)) unlinkSync(tmp); }
}
const ratio = (a,b) => b ? a/b : null;
const known = r => ['confirmed','rejected'].includes(r.reference);
export const candidateMethods = {
  literal_contains: (a,b) => b.normalize('NFC').toLowerCase().includes(a.normalize('NFC').toLowerCase()),
  folded_contains: (a,b) => fold(b).includes(fold(a)),
  folded_prefix: (a,b) => fold(b).startsWith(fold(a))
};
const fold = x => x.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
export function score(rows, name, kind) {
  const pos = rows.filter(r=>r.reference==='confirmed'), neg = rows.filter(r=>r.reference==='rejected');
  const hits = rs => rs.filter(r=>r.predictions[name]==='positive').length;
  const tp=hits(pos), fp=hits(neg), fn=pos.length-tp;
  const result={count:rows.length, knownPositive:pos.length, knownNegative:neg.length,
    unknownReference:rows.length-pos.length-neg.length, positiveHits:tp,
    negativeCandidates:fp, unknownCandidates:hits(rows.filter(r=>!known(r))),
    candidates:hits(rows), knownPositiveRecall:ratio(tp,pos.length)};
  if(kind==='decision') Object.assign(result,{TP:tp,FP:fp,FN:fn,TN_nonincluded:neg.length-fp,
    precision:ratio(tp,tp+fp),recall:ratio(tp,tp+fn),F1:ratio(2*tp,2*tp+fp+fn),
    explicitTN:neg.filter(r=>r.predictions[name]==='negative').length,
    wrongExplicitNegative:pos.filter(r=>r.predictions[name]==='negative').length,
    abstainKnown:rows.filter(r=>known(r)&&r.predictions[name]==='unknown').length});
  return result;
}
const groups = (rows, key) => {
  const m = new Map();
  for(const row of rows) for(const v of key(row)) {if(!m.has(v))m.set(v,[]);m.get(v).push(row);}
  return [...m].sort(([a],[b])=>String(a).localeCompare(String(b),'en'));
};
export function compare(rows, before, after, kind) {
  const transitions=rows.filter(r=>r.predictions[before]!==r.predictions[after]).map(r=>({
    id:r.id,family:r.family,language:r.language,classes:r.classes,reference:r.reference,
    before:r.predictions[before],after:r.predictions[after],evidence:r.evidence,
    stage:kind==='candidate'?'candidate_search':'component_diagnostic'}));
  const lost=transitions.filter(r=>r.reference==='confirmed'&&r.before==='positive'&&r.after!=='positive');
  const wrong=transitions.filter(r=>r.reference==='rejected'&&r.before!=='positive'&&r.after==='positive');
  const newWrongReject=transitions.filter(r=>r.reference==='confirmed'&&r.before!=='negative'&&r.after==='negative');
  const lostExplicitNegative=kind==='decision'?transitions.filter(r=>r.reference==='rejected'&&r.before==='negative'&&r.after!=='negative'):[];
  const gained=transitions.filter(r=>r.reference==='confirmed'&&r.before!=='positive'&&r.after==='positive');
  const a=score(rows,before,kind), b=score(rows,after,kind);
  return {before,after,kind,transitions,lost:lost.map(r=>r.id),newNegativeCandidates:wrong.map(r=>r.id),
    gained:gained.map(r=>r.id),newWrongReject:newWrongReject.map(r=>r.id),
    lostExplicitNegative:lostExplicitNegative.map(r=>r.id),
    decision:lost.length||newWrongReject.length||lostExplicitNegative.length||(kind==='decision'&&wrong.length)
      ?'block':!gained.length&&wrong.length&&b.candidates>a.candidates?'reject_as_standalone':'needs_research',
    statisticalStatus:'descriptive_nonindependent_development_frame',confidenceInterval:null,pValue:null,
    byFamily:groups(rows,r=>[r.family]).map(([family,rs])=>({family,before:score(rs,before,kind),after:score(rs,after,kind)})),
    byLanguage:groups(rows,r=>[r.language]).map(([language,rs])=>({language,before:score(rs,before,kind),after:score(rs,after,kind)})),
    byClass:groups(rows,r=>r.classes).map(([classId,rs])=>({classId,before:score(rs,before,kind),after:score(rs,after,kind)}))};
}
export function candidateRows(reviewed, metadata) {
  assert.ok(reviewed.rows.every(r=>r.role==='development_diagnostic'));
  const forms=new Map(metadata.familyMetadata.rows.map(r=>[r.familyId,r.form]));
  assert.equal(new Set(reviewed.rows.map(r=>r.id)).size,reviewed.rows.length);
  return reviewed.rows.map(r=>{
    const form=forms.get(r.family_id);assert.ok(form);
    const predictions=Object.fromEntries(Object.entries(candidateMethods).map(([m,f])=>[m,f(form,r.lemma)?'positive':'unknown']));
    return {id:r.id,family:r.family_id,language:r.language,classes:r.classes,reference:r.membership_status,
      evidence:r.evidence,lemma:r.lemma,form,predictions};
  });
}
function experimentReport(rows, methods, comparisons, kind) {
  const metrics = Object.fromEntries(methods.map(m=>[m,score(rows,m,kind)]));
  return {kind,metrics,comparisons:comparisons.map(([a,b])=>compare(rows,a,b,kind)),
    rows,independentTestUsed:false,absoluteRecall:null};
}
function liveComponents(workload, reviewed) {
  const reference=new Map(reviewed.map(r=>[r.id,r]));
  assert.equal(workload.rows.length,reference.size);
  const rows=workload.rows.map(r=>{
    const ref=reference.get(r.id);assert.ok(ref);
    assert.equal(r.reference,ref.reference);assert.equal(r.family,ref.family);assert.equal(r.language,ref.language);
    const p={...r.componentPredictions};
    const all=(...m)=>m.every(x=>p[x]==='positive')?'positive':'unknown';
    const any=(...m)=>m.some(x=>p[x]==='positive')?'positive':'unknown';
    p.form_or_semantic=any('formal','semantic_graph');
    p.form_and_semantic=all('formal','semantic_graph');
    p.history_and_semantic=all('historical','semantic_graph');
    p.correspondence_and_semantic=all('correspondence_only','semantic_graph');
    p.integrated=r.decision==='confirmed'?'positive':r.decision==='rejected'?'negative':'unknown';
    assert.ok(Object.values(p).every(x=>['positive','negative','unknown'].includes(x)));
    return {...ref,predictions:p,carrier:r.carrier,exactReading:r.exactReadingRecovered,working:r.working,
      head:r.head,model:r.model,frequency:r.frequency,reasons:r.reasons};
  });
  const methods=Object.keys(rows[0].predictions);
  return experimentReport(rows,methods,methods.filter(m=>m!=='integrated').map(m=>['integrated',m]),'decision');
}
function summarizeFailures(rows) {
  // A diagnostic attribution records observed blockers, not a proven causal order.
  return rows.filter(r=>r.reference==='confirmed'&&!r.working).map(r=>({
    id:r.id,family:r.family,language:r.language,classes:r.classes,evidence:r.evidence,
    blockers:[!r.carrier?'candidate_search':null,!r.exactReading?'lexical_identity':null,
      !r.head?'lexical_head':null,r.frequency!=='confirmed'?'frequency':null,!r.model?'model':null].filter(Boolean),
    pipelineReasons:r.reasons,initialCause:'not_identified_by_replay'}));
}
function main() {
  const args=process.argv.slice(2);
  assert.ok(args.length===2 && ['candidates','full'].includes(args[0]),'usage: experiment.mjs candidates|full REGISTRY');
  const [mode, destination]=args;
  const sha=run('git',['rev-parse','HEAD']).trim();
  assert.equal(run('git',['status','--porcelain','--untracked-files=no']).trim(),'','tracked worktree must be clean');
  run('git',['merge-base','--is-ancestor',base,sha]);
  // Reject changed protocol, labels and archived baseline against the frozen ancestor.
  const protectedPaths=Object.values(paths).filter(x=>x!==paths.registry);
  assert.equal(run('git',['diff','--name-only',base,sha,'--',...protectedPaths]).trim(),'');
  const lock={schema:'interal-stage51-experiment/1',base,sha,mode,split:'development_diagnostic',
    files:Object.fromEntries(Object.entries(paths).map(([k,p])=>[k,fileHash(rel(p))])),
    runner:fileHash(fileURLToPath(import.meta.url)),runtime:process.version};
  const id=digest(lock),folder=join(resolve(destination),id);
  atomic(join(folder,'registration.json'),{id,lock});
  const reviewed=read(rel(paths.reviewed)),meta=read(rel(paths.metadata));
  assert.equal(reviewed.rows.length,93);
  const rows=candidateRows(reviewed,meta);
  const candidates=experimentReport(rows,Object.keys(candidateMethods),
    [['literal_contains','folded_contains'],['folded_contains','folded_prefix']],'candidate');
  atomic(join(folder,'candidates.json'),candidates);
  if(mode==='full') {
    const snapshots=[];
    for(const name of ['cold-a','cold-b','cold-a']) {
      const result=JSON.parse(run('node',[rel('associativvordes/integration-stage-4.9/pipeline.mjs'),join(folder,name)]));
      snapshots.push(result);
    }
    const [a,b,resume]=snapshots;
    for(const file of ['experimental-index.json','evaluation-input.json','source-lock.json'])
      assert.equal(fileHash(join(a.directory,file)),fileHash(join(b.directory,file)));
    assert.ok(resume.performance.stages.every(r=>r.cached));
    const ev=JSON.parse(run('python3',['-B',rel('associativvordes/integration-stage-4.9/evaluate.py'),a.directory]));
    const prior=read(rel(paths.baseline));
    assert.deepEqual(ev.overall,prior.evaluation.overall);
    assert.deepEqual(a.audit,prior.audit);
    assert.equal(a.indexFingerprint,prior.indexFingerprint);
    const components=liveComponents(read(join(a.directory,'evaluation-input.json')),rows);
    atomic(join(folder,'components.json'),components);
    atomic(join(folder,'blockers.json'),summarizeFailures(components.rows));
    atomic(join(folder,'baseline.json'),{evaluation:ev,audit:a.audit,indexFingerprint:a.indexFingerprint,
      sourceLockHash:fileHash(join(a.directory,'source-lock.json')),
      artifactHash:fileHash(join(a.directory,'experimental-index.json'))});
    // Timing is intentionally separated from deterministic experiment identity.
    atomic(join(folder,'performance-'+randomUUID()+'.json'),snapshots.map(x=>x.performance));
  }
  const names=mode==='full'?['registration','candidates','components','blockers','baseline']:['registration','candidates'];
  const manifest={id,mode,split:lock.split,files:Object.fromEntries(names.map(n=>[n,fileHash(join(folder,n+'.json'))])),
    independentTestUsed:false,productionChanged:false,decision:'diagnostic_only'};
  atomic(join(folder,'manifest.json'),manifest);
  console.log(json({id,folder,manifest,candidateMetrics:candidates.metrics}));
}
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) main();
