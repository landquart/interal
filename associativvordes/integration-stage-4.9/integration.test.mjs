import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRootClassifier } from '../root-selection-stage-4.1/classifier.mjs';
import { refreshFrequency } from '../frequency-stage-4.7/refresh.mjs';
import { readSourceLock } from '../frequency-stage-4.7/sources.mjs';
import { buildModelRegistry } from '../model-stage-4.8/registry.mjs';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { openCheckpoints } from './checkpoint.mjs';
import { collectInputs, local, readJson } from './inputs.mjs';
import { calculationStop, routeElement, STEPS } from './policy.mjs';
import { discoverDiagnosticFamilies } from './discovery.mjs';
import { auditIndex, partitionIndex } from './index.mjs';

const scratch = async t => {
  const directory = await mkdtemp(join(tmpdir(), 'interal49-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  return directory;
};

test('root and non-root routes preserve the normative order with distinct lexical screens', async () => {
  const classify = createRootClassifier(await readJson(local('../root-selection-stage-4.1/catalogue.json')));
  const plan = { elementId: 'root:interal:migrar:migrate', form: 'migr', meaning: 'мигрировать', kind: 'root' };
  const outcome = routeElement(plan, classify({ kind: 'normative_root', form: 'migr', rootId: plan.elementId }));
  assert.equal(outcome.state, 'blocked_by_lexical_type');
  assert.deepEqual(outcome.steps.map(row => row.id), STEPS);
  for (const kind of ['preposition', 'affix']) {
    const route = routeElement({ ...plan, kind });
    assert.equal(route.state, 'grammatical_function_review');
    assert.equal(route.steps.find(row => row.id === 'internationalism').applicability, 'root_only');
    assert.equal(route.steps.find(row => row.id === 'deformation_gate').applicability, 'applies');
  }
  assert.equal(calculationStop({ completeInventory: true, retainedP: [7, 8, 9, 10, 11], remainingUpperP: [6] }), true);
  assert.equal(calculationStop({ completeInventory: true, retainedP: [7, 8, 9, 10, 11], remainingUpperP: [7] }), false);
  assert.equal(calculationStop({ completeInventory: false, retainedP: [7, 8, 9, 10, 11], remainingUpperP: [1] }), false);
  assert.equal(calculationStop({ completeInventory: true, retainedP: [7, 8, 9, 10, 11], remainingUpperP: [null] }), false);
});

test('same scopes retain historical proofs, exact heads and real corpus frequencies through recovery and model assignment', async t => {
  const { prior, linguistic, plans, bindings, classifier } = await collectInputs();
  const original = new Map(prior.map(row => [scopeKey(row.scope), row]));
  assert.equal(linguistic.length, original.size);
  assert.equal(digest(prior), digest([...original.values()]));
  const names = new Set(['sonnerie', 'règlement', 'salero']);
  const positive = linguistic.filter(row => row.lexicalHead && names.has(row.scope.lemma));
  assert.equal(positive.length, 3);
  assert.ok(positive.every(row => original.get(scopeKey(row.scope)).lexicalHead === null));
  const negative = linguistic.find(row => row.status === 'proven_negative_membership');
  const unrelated = linguistic.find(row => row.sourceRows?.some(source => source.id === 'fr-reglement-payment'));
  assert.ok(unrelated && !unrelated.workingMembership);
  const localRows = [...positive, negative, unrelated];
  const localBindings = bindings.filter(row => positive.some(item => scopeKey(item.scope) === row.scope));
  const allSources = await readSourceLock();
  const sources = allSources.sources.filter(row => /lexik\.wikipedia|lifcach_1/.test(row.id));
  const attestations = (await readJson(local('../frequency-stage-4.7/attestations.json')))
    .filter(row => positive.some(item => item.scope.lexemeId === row.lexemeId));
  const lock = { ...allSources, sources };
  const directory = await scratch(t);
  const before = await refreshFrequency({ linguistic: localRows, lock, attestations, directory });
  assert.equal(before.decisions.filter(row => row.workingMembership).length, 0);
  for (const source of sources) {
    await mkdir(join(directory, source.language), { recursive: true });
    const path = fileURLToPath(local('../frequency lists/' + source.id));
    await symlink(path, join(directory, source.id));
  }
  const after = await refreshFrequency({ linguistic: localRows, lock, attestations, directory, previous: before });
  assert.equal(after.history.at(-1).changes.filter(row => row.restoredMembership).length, 3);
  const modelRegistry = buildModelRegistry({ decisions: after.decisions, classifier, bindings: localBindings, sources });
  const discovery = discoverDiagnosticFamilies({ plans, rows: after.decisions, bindings: localBindings, classifier,
    modelSearch: { rows: [], receipts: after.receipts }, proposals: [] });
  assert.ok(discovery.families.some(family => family.paths.some(path => path.kind === 'reviewed_graph_edge')));
  assert.ok(discovery.families.flatMap(family => family.tasks).some(task => task.origins.some(origin => origin.channel === 'confirmed_allomorph')));
  const index = partitionIndex({ plans, frequency: after, discovery, modelRegistry, sourceFingerprint: 'test' });
  assert.equal(auditIndex(index, lock).working, 3);
  assert.equal(auditIndex(index, lock).calculationEntries, 3);
  assert.equal(index.excluded.length, 1);
  assert.ok(index.deferred.some(row => row.id === scopeKey(unrelated.scope)));
  const forged = structuredClone(index);
  forged.working[0].scope.senseId = 'wrong-sense';
  assert.throws(() => auditIndex(forged, lock), /checksum/);
});

test('immutable checkpoints survive interruption, detect corruption and preserve older snapshots', async t => {
  const directory = await scratch(t);
  const a = await openCheckpoints(directory, { source: 'v1' });
  await assert.rejects(a.stage('frequency', () => { throw Error('interrupted'); }), /interrupted/);
  assert.deepEqual(await a.stage('frequency', () => [1]), [1]);
  const resumed = await openCheckpoints(directory, { source: 'v1' });
  assert.deepEqual(await resumed.stage('frequency', () => { throw Error('cache miss'); }), [1]);
  assert.equal(resumed.telemetry[0].cached, true);
  const b = await openCheckpoints(directory, { source: 'v2' });
  assert.deepEqual(await b.stage('frequency', () => [2]), [2]);
  assert.deepEqual(await a.stage('frequency', () => [3]), [1]);
  await writeFile(join(b.scope, 'frequency.json'), JSON.stringify({ payload: [3] }));
  await assert.rejects(b.stage('frequency', () => [2]), /checksum mismatch/);
});
