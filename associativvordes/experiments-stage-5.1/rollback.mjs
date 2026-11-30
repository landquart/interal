// Restore an immutable experimental snapshot. Never writes any production pointer.
import {readFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {atomic} from './experiment.mjs';
import {digest} from '../historical-analysis-stage-4.3/graph.mjs';

const read=p=>JSON.parse(readFileSync(p,'utf8'));
const hash=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
export function restoreSnapshot(registry,scenario,destination) {
  assert.match(scenario,/^[a-z][a-z0-9_]*$/);
  const manifest=read(join(registry,'manifest.json'));
  const registration=read(join(registry,'registration.json'));
  const reportPath=join(registry,'report.json');
  assert.equal(manifest.id,registration.id);
  assert.equal(manifest.reportSHA256,hash(reportPath));
  const report=read(reportPath),receipt=manifest.artifacts[scenario];
  assert.ok(receipt && report.results[scenario]);
  assert.deepEqual(receipt,report.results[scenario]);
  const path=join(registry,scenario+'.json');
  assert.equal(hash(path),receipt.artifactSHA256);
  const artifact=read(path);
  const {fingerprint,...payload}=artifact.index;
  assert.equal(fingerprint,receipt.indexFingerprint);
  assert.equal(digest(payload),fingerprint);
  const selection={schema:'interal-stage51-experimental-rollback/1',sourceExperiment:manifest.id,
    scenario,indexFingerprint:fingerprint,sourceArtifactSHA256:receipt.artifactSHA256,
    index:artifact.index,productionChanged:false};
  atomic(destination,selection);
  return {indexFingerprint:fingerprint,sourceExperiment:manifest.id,scenario,productionChanged:false};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  assert.equal(process.argv.length,5,'usage: rollback.mjs ABLATION_REGISTRY SCENARIO OUTPUT');
  console.log(JSON.stringify(restoreSnapshot(resolve(process.argv[2]),process.argv[3],resolve(process.argv[4]))));
}
