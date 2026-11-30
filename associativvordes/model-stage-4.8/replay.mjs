import { readFile, mkdir, writeFile, rename, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { STATUS, scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { readSourceLock } from '../frequency-stage-4.7/sources.mjs';
import { compileModelClassifier } from './classifier.mjs';
import { components, documentaryGraph } from './documentary.mjs';
import { discoverModels } from './discovery.mjs';
import { evaluateControls } from './experiment.mjs';
import { buildModelRegistry } from './registry.mjs';

const readJson = async path => JSON.parse(await readFile(path, 'utf8'));
const fromModule = path => readJson(new URL(path, import.meta.url));
const { positionals, values } = parseArgs({ allowPositionals: true, options: {
  previous: { type: 'string' }, bindings: { type: 'string' }, sources: { type: 'string' }
} });
if (positionals.length !== 2) throw Error('Provide stage 4.7 snapshot and a fresh output directory');

const [snapshot, historical, bindingRows, controls, proposals, sourceLock, nativeReview, previous, extraBindings] = await Promise.all([
  readJson(positionals[0]), fromModule('../historical-analysis-stage-4.3/reviewed-graph.json'), fromModule('./bindings.json'),
  fromModule('./controls.json'), fromModule('../discovery-stage-4.5/model-cache.json'), readSourceLock(),
  fromModule('../semantic-stage-4.6/native-new-review.json'), values.previous ? readJson(values.previous) : null,
  values.bindings ? readJson(values.bindings) : []
]);
if (snapshot.schema !== 'interal-frequency-refresh/1' || !Array.isArray(snapshot.decisions)) throw Error('Invalid 4.7 snapshot');
const byReview = new Map();
for (const row of snapshot.decisions) {
  for (const item of row.sourceRows ?? []) byReview.set(item.id, row);
  const loc = row.identity?.sourceLocator?.id;
  if (loc && nativeReview.some(item => item.id === loc)) byReview.set(loc, row);
}
const bindings = bindingRows.map(([reference, language, element, lemma, nationalForm, anchor, target]) => {
  const row = byReview.get(reference);
  if (!row || row.scope.language !== language || row.scope.lemma !== lemma || row.scope.nationalForm !== nationalForm ||
    row.linguisticStatus !== STATUS.admissible) throw Error('Stale exact-scope binding ' + reference);
  return { scope: scopeKey(row.scope), familyId: row.scope.familyId, elementId: row.scope.elementId,
    element, language, kind: 'root', lemma, nationalForm, routes: [{ anchor, target }], reference };
}).concat(extraBindings);

const supplement = documentaryGraph(historical);
const classifier = compileModelClassifier({ historical, supplement, marks: supplement.marks, components });
const discovery = await discoverModels({ classifier, bindings, proposals, sourceLock, directory: values.sources });
const registry = buildModelRegistry({
  decisions: snapshot.decisions, classifier, bindings, sources: sourceLock.sources,
  discoveries: discovery.summary, previous
});
const comparison = evaluateControls(controls, classifier);

const statusCounts = Object.fromEntries([...new Set(registry.reviews.map(row => row.status))].sort().map(key =>
  [key, registry.reviews.filter(row => row.status === key).length]));
const total = snapshot.decisions.filter(row => row.workingMembership).length;
const calc = registry.samples.flatMap(sample => sample.selection);
const report = {
  sourceRevision: '70129efa90e8e0b50b4ee8f8b0988e71a1ffbda8',
  frequencySnapshot: snapshot.snapshotSHA256, graph: registry.graph, registry: registry.fingerprint,
  snapshotDecisions: snapshot.decisions.length,
  admissibleReadings: snapshot.decisions.filter(row => row.linguisticStatus === STATUS.admissible).length,
  registeredAdmissibleReadings: registry.families.reduce((n, row) => n + row.linguistic.length, 0),
  linkedReadings: bindings.length, modelAssignmentStates: statusCounts,
  registryModels: registry.models.length,
  confirmedWorkingInput: total, workingRetained: registry.preservedWorking.length,
  calculationSample: calc.length, repeatedModels: calc.length - new Set(calc.map(x => x.modelId)).size,
  discovery: discovery.summary, controls: comparison.cases.length, developmentMetrics: comparison.overall,
  independentTestUsed: false
};
const output = positionals[1], staging = output + '.partial-' + process.pid;
await mkdir(staging);
try {
  for (const [name, data] of Object.entries({ registry, comparison, discovery, report, bindings, evidence: { ...supplement, components } })) {
    await writeFile(join(staging, name + '.json'), JSON.stringify(data, null, 2) + '\n', { flag: 'wx' });
  }
  await rename(staging, output);
} finally {
  await rm(staging, { recursive: true, force: true });
}
console.log(JSON.stringify({ ...report, developmentMetrics: undefined }));
