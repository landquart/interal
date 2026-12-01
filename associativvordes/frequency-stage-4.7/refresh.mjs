import { stable } from '../lexical-identity-stage-4.2/identity.mjs';
import { applyFrequencyReceipt, scopeKey, STATUS } from '../semantic-stage-4.6/engine.mjs';
import { associationScore } from '../semantic-stage-4.6/association.mjs';
import { affixAcceptance, affixSupport, rankRootModels, selectRepresentatives } from './scoring.mjs';
import { prepareFrequency } from './engine.mjs';
import { sha256 } from './sources.mjs';

export async function refreshFrequency({ linguistic, lock, attestations = [], directory, matchMode = 'scan', lookupStats, sourceLoader, previous, modelAssignments = previous?.modelAssignments ?? [] }) {
  const identity = sha256(stable(linguistic));
  if (previous && (previous.schema !== 'interal-frequency-refresh/1' || previous.linguisticSHA256 !== identity)) {
    throw new Error('Refresh requires the same verified linguistic decisions');
  }
  const eligible = linguistic.filter(row => row.linguisticStatus === STATUS.admissible);
  const assignments = new Map(modelAssignments.map(row => [row.scope, row]));
  const validScopes = new Set(eligible.map(row => scopeKey(row.scope)));
  if (assignments.size !== modelAssignments.length || modelAssignments.some(row =>
    !validScopes.has(row.scope) || !row.modelId || !row.evidence?.length ||
    !['root', 'preposition', 'affix'].includes(row.kind))) throw new Error('Invalid scoped model assignments');
  const { receipts, lookup } = await prepareFrequency({
    lock, queries: eligible.map(row => ({ ...row.scope, ...(row.identity?.pos ? { pos: row.identity.pos } : {}) })),
    attestations, directory, matchMode, lookupStats, sourceLoader
  });
  const decisions = linguistic.map(row => {
    const frequency = lookup(row.scope);
    if (!frequency) return row;
    const model = assignments.get(frequency.scope);
    const updated = applyFrequencyReceipt(model ? { ...row, modelId: model.modelId, elementKind: model.kind } : row, frequency);
    if (!row.association?.request) return updated;
    return { ...updated, association: associationScore(row.association.request, {
      primary: row.association.rawPrimary, reviewer: row.association.rawReviewer, frequency
    }) };
  });
  const representatives = selectRepresentatives(decisions);
  const byScope = new Map(decisions.map(row => [scopeKey(row.scope), row]));
  const rankedModels = rankRootModels(representatives, byScope);
  const unassignedModels = decisions.filter(row => row.workingMembership && !row.modelId).map(row => scopeKey(row.scope));
  const affixFamilies = new Map();
  for (const model of representatives) {
    const candidates = model.alternatives.map(scope => byScope.get(scope));
    const { scope } = candidates[0];
    if (candidates[0].elementKind !== 'affix') continue;
    const languages = affixFamilies.get(scope.familyId) ?? new Map();
    const groups = languages.get(scope.language) ?? [];
    groups.push(candidates);
    languages.set(scope.language, groups);
    affixFamilies.set(scope.familyId, languages);
  }
  const affixes = [...affixFamilies].map(([familyId, languages]) => {
    const support = [...languages].map(([language, models]) => {
      const winners = models.flatMap(group => group.length === 1 ? group : []);
      // A model that can enter the five most frequent must retain every
      // feasible representative until interval ordering resolves it.
      const viable = models.filter(group =>
        models.filter(other => other !== group && Math.min(...other.map(row => row.frequency.interval[0])) >
          Math.max(...group.map(row => row.frequency.interval[1]))).length < 5);
      if (viable.length > 5 || viable.some(group => group.length !== 1)) {
        return { language, status: 'selection_undetermined',
          possible: viable.flat().map(row => scopeKey(row.scope)) };
      }
      return affixSupport(lock.sources.filter(row => row.language === language),
        winners.filter(row => viable.some(group => group.includes(row))));
    });
    return { familyId, support, acceptance: support.some(row => row.status === 'selection_undetermined') ?
      { status: 'undetermined' } : affixAcceptance(support) };
  });
  const excluded = decisions.filter(row => row.linguisticStatus === STATUS.admissible && row.frequency.status !== 'confirmed');
  const priorByScope = new Map((previous?.decisions ?? []).map(row => [scopeKey(row.scope), row]));
  const changes = decisions.flatMap(row => {
    const scope = scopeKey(row.scope);
    const before = priorByScope.get(scope);
    if (!before || row.frequency?.receiptSHA256 === before.frequency?.receiptSHA256 &&
      row.workingMembership === before.workingMembership) return [];
    return [{ scope, before: before.frequency, after: row.frequency,
      restoredFrequency: before.frequency.status !== 'confirmed' && row.frequency.status === 'confirmed',
      restoredMembership: !before.workingMembership && row.workingMembership }];
  });
  const snapshotSHA256 = sha256(stable({ identity, receipts, decisions, representatives, rankedModels, unassignedModels, affixes }));
  const history = previous?.snapshotSHA256 === snapshotSHA256 ? previous.history : [
    ...(previous?.history ?? []),
    { previous: previous?.snapshotSHA256 ?? null, snapshotSHA256, changes,
      representativesBefore: previous?.representatives ?? [], representativesAfter: representatives }
  ];
  return { schema: 'interal-frequency-refresh/1', snapshotSHA256, linguisticSHA256: identity,
    linguistic, decisions, receipts, representatives, rankedModels, unassignedModels, modelAssignments, affixes, excluded, history };
}
