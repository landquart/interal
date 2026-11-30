import { STATUS, scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { LANGUAGES, calculationStop } from './policy.mjs';

export function partitionIndex({ plans, frequency, discovery, modelRegistry, sourceFingerprint }) {
  const groups = { working: [], frequencyPending: [], excluded: [], deferred: [] };
  const idSet = new Set();
  for (const row of frequency.decisions) {
    const id = scopeKey(row.scope);
    if (idSet.has(id)) throw Error('Repeated exact decision');
    idSet.add(id);
    const bucket = row.workingMembership ? 'working' : row.status === STATUS.negative ? 'excluded' :
      row.linguisticStatus === STATUS.admissible && row.frequency?.status !== 'confirmed' &&
      row.frequency?.status !== 'contradictory' ? 'frequencyPending' : 'deferred';
    groups[bucket].push({ id, ...row });
  }
  const unreviewed = discovery.families.flatMap(family => family.candidates.filter(row => !row.scopes.length)
    .map(row => ({ ...row, familyId: family.familyId, elementId: family.elementId })));
  const selected = modelRegistry.samples;
  const search = discovery.families.map(row => {
    const samples = selected.filter(sample => row.familyId && sample.familyId === row.familyId);
    const unknownCount = row.candidates.filter(candidate => !candidate.scopes.length).length;
    return { elementId: row.elementId, candidateBuckets: row.candidates.length, finiteInventoryExhausted: row.exhaustive,
      openVocabularyExhausted: false, unknownCount, calculation: samples.map(sample => ({
        language: sample.language, stopped: calculationStop({
          completeInventory: discovery.inventory.openVocabularyExhausted && row.exhaustive,
          retainedP: sample.selection.flatMap(entry => entry.P ? [entry.P[0]] : []),
          remainingUpperP: Array(unknownCount).fill(100)
        })
      })) };
  });
  const result = {
    schema: 'interal-experimental-family-index/1', sourceFingerprint, languages: LANGUAGES,
    plans, ...groups, unreviewed, search,
    modelRegistry, corpusReceipts: frequency.receipts,
    discoveryReceipt: { schema: discovery.schema, sourceFingerprint: discovery.sourceFingerprint, inventory: discovery.inventory }
  };
  return { ...result, fingerprint: digest(result) };
}

export function auditIndex(index, lock) {
  const { fingerprint, ...data } = index;
  if (digest(data) !== fingerprint) throw Error('Index checksum mismatch');
  const decisions = new Map();
  for (const bucket of ['working', 'frequencyPending', 'excluded', 'deferred']) {
    for (const row of index[bucket]) {
      if (row.id !== scopeKey(row.scope) || decisions.has(row.id)) throw Error('Decision scope duplicated or changed');
      decisions.set(row.id, row);
      if ((bucket === 'working') !== row.workingMembership) throw Error('Working partition mismatch');
    }
  }
  const sources = new Map(lock.sources.map(row => [row.id, row]));
  for (const row of index.working) {
    const scope = row.scope;
    const heads = row.headAlternatives.filter(head => head.status === 'confirmed' && head.headId === row.lexicalHead);
    const positive = row.frequency.evidence.filter(observation => observation.ipm[0] > 0 &&
      sources.get(observation.sourceId)?.sha256 === observation.sourceSHA256 &&
      sources.get(observation.sourceId)?.language === scope.language && observation.lexemeId === scope.lexemeId &&
      (observation.senseId === null || observation.senseId === scope.senseId) && row.frequency.observations.some(record =>
        record.sourceId === observation.sourceId && record.sourceSHA256 === observation.sourceSHA256 && record.status === 'positive'));
    if (!scope.familyId || heads.length !== 1 || row.identity.senseId !== scope.senseId ||
      row.identity.lexemeId !== scope.lexemeId || !Object.values(row.gates).every(Boolean) ||
      row.semantic.status !== 'documented_path' || row.correspondence.status !== 'confirmed' ||
      !row.morphologicalAnalysis.length || !row.etymologicalPaths.length || !positive.length) throw Error('Incomplete working evidence chain');
  }
  const ids = new Set(index.working.map(row => row.id));
  const retained = new Set(index.modelRegistry.preservedWorking);
  if (retained.size !== ids.size || [...ids].some(id => !retained.has(id))) throw Error('Model layer lost working membership');
  for (const row of decisions.values()) {
    if (row.linguisticStatus !== STATUS.admissible) continue;
    const expected = lock.sources.filter(source => source.language === row.scope.language);
    const observations = new Map(row.frequency.observations.map(obs => [obs.sourceId, obs]));
    if (observations.size !== row.frequency.observations.length || observations.size !== expected.length ||
      expected.some(source => observations.get(source.id)?.sourceSHA256 !== source.sha256)) throw Error('Frequency observations lost');
  }
  const sampleIds = new Set();
  for (const sample of index.modelRegistry.samples) {
    if (sample.selection.length > 5) throw Error('Calculation cap exceeded');
    for (const item of sample.selection) {
      const row = decisions.get(item.scope);
      const model = index.modelRegistry.models.find(model => model.id === item.modelId);
      if (!ids.has(item.scope) || sampleIds.has(item.modelId) || model?.representative !== item.scope ||
          sample.familyId !== row.scope.familyId || sample.language !== row.scope.language ||
          item.F.some((value, i) => value !== row.frequency.interval[i]) ||
          (item.P && item.P.some((value, i) => value !== item.F[i] * item.A[i] / 100))) throw Error('Invalid calculation entry');
      sampleIds.add(item.modelId);
    }
  }
  return { scopedDecisions: decisions.size, working: ids.size, frequencyPending: index.frequencyPending.length,
    excluded: index.excluded.length, deferred: index.deferred.length, unreviewed: index.unreviewed.length,
    models: index.modelRegistry.models.length, calculationEntries: sampleIds.size, repeatedModels: 0 };
}
