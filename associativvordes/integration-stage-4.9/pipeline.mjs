import { createReadStream } from 'node:fs';
import { readFile, readdir, stat } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { refreshFrequency } from '../frequency-stage-4.7/refresh.mjs';
import { readSourceLock } from '../frequency-stage-4.7/sources.mjs';
import { discoverModels } from '../model-stage-4.8/discovery.mjs';
import { buildModelRegistry } from '../model-stage-4.8/registry.mjs';
import { evaluateControls } from '../model-stage-4.8/experiment.mjs';
import { STATUS, scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { associationRequest, associationScore } from '../semantic-stage-4.6/association.mjs';
import { collectInputs, local, readJson } from './inputs.mjs';
import { discoverDiagnosticFamilies } from './discovery.mjs';
import { auditIndex, partitionIndex } from './index.mjs';
import { lexicalKey } from './policy.mjs';
import { openCheckpoints, publishJson } from './checkpoint.mjs';

const BASE = 'c6fa353a52c3b427c76251137524a2cb55b5dd1a';
const PRODUCTION = 'e924caed1e6944ef286ecb15d41b916214033267';
const hash = data => createHash('sha256').update(data).digest('hex');
const archivedBaseline = '../evaluation-stage-3.4/results/development-details.jsonl.gz';
const protectedPaths = [
  '../root-selection-stage-4.1', '../lexical-identity-stage-4.2', '../historical-analysis-stage-4.3',
  '../national-correspondence-stage-4.4', '../discovery-stage-4.5', '../semantic-stage-4.6',
  '../frequency-stage-4.7', '../model-stage-4.8', './',
  '../experimental-stage-3.2/reviewed-cases.json', '../js',
  '../evaluation-stage-3.3/reference.py', '../evaluation-stage-3.4/methodology.py', archivedBaseline,
  '../../audit/associative-index-stage-4.2',
  '../../audit/associative-index-stage-4.4', '../normative',
  '../../shared/control-language-demographics.mjs', '../../shared/methodology-calculation.mjs',
  '../../shared/associative-affix-calculation.mjs'
];

async function pinnedBytes() {
  const pins = {};
  for (const path of protectedPaths) {
    const url = local(path);
    if ((await stat(url)).isDirectory()) {
      // All immediate versioned code/data files used by these stages.
      const names = (await readdir(url, { withFileTypes: true })).filter(row => row.isFile()).map(row => row.name).sort();
      const directory = fileURLToPath(url);
      for (const name of names) pins[path + '/' + name] = hash(await readFile(join(directory, name)));
    } else pins[path] = hash(await readFile(url));
  }
  return pins;
}

function applyAssociationReviews(linguistic, plans, reviews) {
  const index = new Map(reviews.map(row => [row.scope, row]));
  if (index.size !== reviews.length) throw Error('Repeated association review scope');
  const byElement = new Map(plans.map(row => [row.elementId, row]));
  const results = linguistic.map(row => {
    if (row.linguisticStatus !== STATUS.admissible) return row;
    const scope = scopeKey(row.scope);
    const plan = byElement.get(row.scope.elementId);
    if (plan.kind === 'affix') return row;
    const request = row.association?.request ?? associationRequest(row.scope, {
      form: plan.form, targetMeaning: plan.meaning, gloss: row.identity.gloss,
      swow: { status: 'unavailable', forward: null, reverse: null }
    });
    const data = index.get(scope);
    index.delete(scope);
    const score = associationScore(request, { primary: data?.primary ?? row.association?.rawPrimary,
      reviewer: data?.reviewer ?? row.association?.rawReviewer });
    if (data && !score.reviewComplete) throw Error('Invalid independent association receipts: ' + scope);
    return { ...row, association: score };
  });
  if (index.size) throw Error('Association review outside eligible indexed route');
  return results;
}

function benchmarkCases({ review, discovery, frequency, modelRegistry, baseline, plans }) {
  const byScope = new Map(frequency.decisions.map(row => [scopeKey(row.scope), row]));
  const modelScopes = new Map(modelRegistry.models.flatMap(model => model.readings.map(row => [row.scope, model.id])));
  const candidates = new Map(discovery.families.flatMap(group => group.candidates.map(row =>
    [lexicalKey(group.elementId, row.language, row.lemma), row])));
  const baselineCases = new Map(baseline.filter(row => row.tier === 'targeted_review').map(row => [row.id, row]));
  const kinds = new Map(plans.map(plan => [plan.elementId, plan.kind]));
  return review.cases.map(item => {
    const original = baselineCases.get(item.id);
    const scope = scopeKey(item.query), row = byScope.get(scope);
    const lexical = candidates.get(lexicalKey(item.query.elementId, item.language, item.lemma));
    if (!original || original.family_id !== item.familyId || original.language !== item.language ||
        original.lemma !== item.lemma || original.label !== item.reference || !row) throw Error('Baseline workload mismatch: ' + item.id);
    const key = row.status === STATUS.negative ? 'rejected' : row.linguisticStatus === STATUS.admissible ? 'confirmed' : 'unresolved';
    return { id: item.id, family: item.familyId, language: item.language, elementKind: kinds.get(item.query.elementId),
      classes: item.classes, difficulty: item.difficulty, reference: item.reference,
      baselineCarrier: original.carrier_found, baselineProof: original.prediction,
      carrier: !!lexical, exactReadingRecovered: lexical?.scopes.some(q => scopeKey(q) === scope) ?? false,
      decision: key, working: row.workingMembership, head: row.lexicalHead, model: modelScopes.get(scope) ?? null,
      morphology: row.gates?.historicalMorphology ?? null, correspondence: row.correspondence?.status ?? null,
      linguisticSense: row.identity?.senseVerified === true && row.identity?.gloss === item.sense,
      frequency: row.frequency?.status, reasons: row.reasons, componentPredictions: item.predictions };
  });
}

export async function build({ directory, associationReviews = [], sourceDirectory }) {
  const sourceLock = await readSourceLock();
  const baseline = gunzipSync(await readFile(local(archivedBaseline))).toString().trim().split('\n').map(JSON.parse);
  const attestations = await readJson(local('../frequency-stage-4.7/attestations.json'));
  // An explicit alternate directory is a different input, even if a
  // configured corpus there is missing. Per-file receipts bind actual bytes.
  const sourceAvailability = [];
  for (const source of sourceLock.sources) {
    const path = join(sourceDirectory ?? fileURLToPath(local('../frequency lists/')), source.id);
    try {
      const digest = createHash('sha256');
      for await (const chunk of createReadStream(path)) digest.update(chunk);
      sourceAvailability.push({ id: source.id, bytes: digest.digest('hex') });
    } catch (error) {
      if (!['ENOENT', 'EACCES', 'EISDIR'].includes(error.code)) throw error;
      sourceAvailability.push({ id: source.id, unavailable: error.code });
    }
  }
  const lock = { schema: 'interal-stage49-lock/1', base: BASE, productionReference: PRODUCTION,
    codeAndData: await pinnedBytes(), approvedSources: sourceLock.sources, actualSources: sourceAvailability,
    associationReviews };
  const checkpoints = await openCheckpoints(directory, lock);
  const inputs = await collectInputs();
  const { plans, bindings, classifier } = inputs;
  const linguistic = applyAssociationReviews(inputs.linguistic, plans, associationReviews);
  const proposals = await readJson(local('../discovery-stage-4.5/model-cache.json'));
  const modelSearch = await checkpoints.stage('model-search', () => discoverModels({
    classifier, bindings, proposals, sourceLock, directory: sourceDirectory
  }));
  const discovery = await checkpoints.stage('family-discovery', () => discoverDiagnosticFamilies({
    plans, rows: linguistic, classifier, bindings, modelSearch, proposals
  }));
  const frequency = await checkpoints.stage('frequency', () => refreshFrequency({
    linguistic, lock: sourceLock, attestations, directory: sourceDirectory
  }));
  const registry = await checkpoints.stage('model-registry', () => buildModelRegistry({
    decisions: frequency.decisions, classifier, bindings, sources: sourceLock.sources, discoveries: modelSearch.summary
  }));
  const index = await checkpoints.stage('experimental-index', () => partitionIndex({ plans, frequency, discovery,
    modelRegistry: registry, sourceFingerprint: checkpoints.fingerprint }));
  const audit = auditIndex(index, sourceLock);
  const evaluation = {
    production: PRODUCTION, scope: 'same 93 documented stage 3.2 cases; replay on a development inventory',
    rows: benchmarkCases({ review: inputs.review, discovery, frequency, modelRegistry: registry, baseline, plans }),
    correspondenceControls: inputs.review.controls,
    models: evaluateControls(await readJson(local('../model-stage-4.8/controls.json')), classifier),
    discovery: {
      candidateBuckets: discovery.families.reduce((n, row) => n + row.candidates.length, 0),
      finitePasses: discovery.families.filter(row => row.exhaustive).length,
      graphSteps: discovery.families.reduce((n, row) => n + row.stats.graphEdges, 0),
      processedTasks: discovery.families.reduce((n, row) => n + row.processed, 0),
      ...discovery.inventory, modelSearch: modelSearch.summary
    }
  };
  await publishJson(join(checkpoints.scope, 'audit.json'), audit);
  await publishJson(join(checkpoints.scope, 'evaluation-input.json'), evaluation);
  return { index, audit, evaluation, lock, directory: checkpoints.scope, telemetry: checkpoints.telemetry };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const { positionals, values } = parseArgs({ allowPositionals: true, options: {
    sources: { type: 'string' }, 'association-reviews': { type: 'string' }
  } });
  if (positionals.length !== 1) throw Error('Provide a directory for immutable snapshots or resumption');
  const started = process.hrtime.bigint();
  const result = await build({ directory: positionals[0], sourceDirectory: values.sources,
    associationReviews: values['association-reviews'] ? await readJson(values['association-reviews']) : [] });
  const ms = Number(process.hrtime.bigint() - started) / 1e6;
  console.log(JSON.stringify({ indexFingerprint: result.index.fingerprint, directory: result.directory, audit: result.audit,
    performance: { ms, maxRSSKiB: process.resourceUsage().maxRSS,
      indexBytes: (await stat(join(result.directory, 'experimental-index.json'))).size,
      candidateBucketsPerSecond: result.evaluation.discovery.candidateBuckets / (ms / 1000), stages: result.telemetry } }));
}
