import { stable } from '../lexical-identity-stage-4.2/identity.mjs';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { scopeKey, STATUS } from '../semantic-stage-4.6/engine.mjs';
import { affixAcceptance, affixSupport, selectRepresentatives } from '../frequency-stage-4.7/scoring.mjs';
import { ASSOCIATIVE_AFFIX_MAX_WORDS } from '../../shared/associative-affix-calculation.mjs';

const ROOT_CALCULATION_LIMIT = 5;
const order = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const uniq = values => [...new Set(values)].sort(order);
const bucketKey = (family, language) => stable([family, language]);
const validInterval = row => Array.isArray(row) && row.length === 2 &&
  row.every(x => Number.isFinite(x) && x >= 0 && x <= 100) && row[0] <= row[1];
const point = row => row[0] === row[1];
const F = row => row.frequency.interval;
const A = row => validInterval(row.association?.A) ? row.association.A : [0, 100];
const P = row => F(row).map((value, i) => value * A(row)[i] / 100);
const hull = intervals => [Math.min(...intervals.map(x => x[0])), Math.max(...intervals.map(x => x[1]))];

function dominates(a, b, affix) {
  if (a.score[0] > b.score[1]) return true;
  if (affix || !point(a.score) || !point(b.score) || a.score[0] !== b.score[0] ||
      !a.chosen || !b.chosen || !point(a.A) || !point(b.A) || !point(a.F) || !point(b.F)) return false;
  return (b.A[0] - a.A[0] || b.F[0] - a.F[0] ||
    a.chosen.scope.lemma.localeCompare(b.chosen.scope.lemma, a.chosen.scope.language)) < 0;
}

function formSample(bucket, models, unassigned, byScope, sources) {
  const affix = bucket.kind === 'affix';
  const limit = affix ? ASSOCIATIVE_AFFIX_MAX_WORDS : ROOT_CALCULATION_LIMIT;
  const scored = models.filter(model => model.working.length).map(model => {
    const pool = model.possibleRepresentatives.map(key => byScope.get(key));
    const chosen = model.representative ? byScope.get(model.representative) : null;
    return { id: model.id, chosen, F: hull(pool.map(F)), A: hull(pool.map(A)),
      score: hull(pool.map(affix ? F : P)), possibleRepresentatives: model.possibleRepresentatives };
  });
  const possible = scored.filter(a => scored.filter(b => a !== b && dominates(b, a, affix)).length < limit);
  // A candidate with an unknown assignment may still join a leading model
  // or form a new one. P cannot exceed F.
  const cutoff = scored.length < limit ? -Infinity :
    scored.map(row => row.score[0]).sort((a, b) => b - a)[limit - 1];
  const pending = unassigned.filter(row => F(row)[1] >= cutoff).map(row => scopeKey(row.scope));
  const chosen = possible.filter(row => !!row.chosen);
  const duplicateLexeme = affix && new Set(chosen.map(row => row.chosen.scope.lexemeId)).size !== chosen.length;
  const complete = !pending.length && possible.length <= limit && chosen.length === possible.length && !duplicateLexeme;
  const sorted = rows => [...rows].sort((a, b) => dominates(a, b, affix) ? -1 : dominates(b, a, affix) ? 1 : b.score[0] - a.score[0] || order(a.id, b.id));
  const ordered = sorted(chosen);
  const rankResolved = ordered.every((row, i) => !i || dominates(ordered[i - 1], row, affix));
  const selection = complete ? ordered.map(row => ({ modelId: row.id, scope: scopeKey(row.chosen.scope),
    F: F(row.chosen), A: A(row.chosen), P: affix ? null : P(row.chosen) })) : [];
  const support = affix && selection.length && sources.length ? affixSupport(sources,
    ordered.map(row => ({ ...row.chosen, modelId: row.id }))) : null;
  return { familyId: bucket.familyId, language: bucket.language, kind: bucket.kind,
    policy: affix ? 'F' : 'P', status: !scored.length && !pending.length ? 'empty' : complete ? 'confirmed' : 'undetermined',
    orderResolved: complete && rankResolved, selection, pending, duplicateLexeme,
    possible: sorted(possible).map(({ chosen: _, ...row }) => row), support };
}

export function buildModelRegistry({ decisions, classifier, bindings, sources = [], discoveries = [], previous }) {
  if (previous && previous.schema !== 'interal-model-registry/1') throw Error('Invalid previous model snapshot');
  const modelMap = new Map(), scopeRows = new Map(), buckets = new Map(), answers = new Map();
  const bindingMap = new Map(bindings.map(row => [row.scope, row]));
  if (bindingMap.size !== bindings.length) throw Error('Repeated model binding scope');
  for (const row of decisions) {
    const key = scopeKey(row.scope);
    if (scopeRows.has(key)) throw Error('Duplicate lexical reading scope');
    scopeRows.set(key, row);
    if (row.workingMembership && (row.linguisticStatus !== STATUS.admissible ||
        row.frequency?.status !== 'confirmed' || !row.lexicalHead || !validInterval(F(row)))) {
      throw Error('Working member requires verified stage 4.7 frequency and head');
    }
    const binding = bindingMap.get(key) ?? classifier.bindExactScope?.(row);
    if (binding && row.linguisticStatus === STATUS.admissible) {
      const { familyId, language, elementId, lemma } = row.scope;
      if (binding.familyId !== familyId || binding.language !== language || binding.elementId !== elementId || binding.nationalForm !== row.scope.nationalForm ||
          binding.lemma !== lemma || binding.inflection) throw Error('Invalid exact model binding');
      answers.set(key, classifier.classify(binding));
    }
    if (row.linguisticStatus !== STATUS.admissible || !row.scope.familyId) continue;
    const { familyId, language } = row.scope;
    const bucket = bucketKey(familyId, language);
    const group = buckets.get(bucket) ?? { familyId, language, kind: binding?.kind ?? row.elementKind ?? null, scopes: [] };
    const kind = binding?.kind ?? row.elementKind ?? group.kind;
    if (group.kind && kind !== group.kind) throw Error('Inconsistent normative element kind');
    group.kind = kind;
    group.scopes.push(key);
    buckets.set(bucket, group);
    const answer = answers.get(key);
    if (!answer?.modelId) continue;
    const model = modelMap.get(answer.modelId) ?? { id: answer.modelId, familyId, language, kind,
      component: answer.component, readings: [], working: [] };
    model.readings.push({ scope: key, lexemeId: row.scope.lexemeId, senseId: row.scope.senseId, lemma: row.scope.lemma,
      alternatives: answer.alternatives, evidence: answer.evidence });
    if (row.workingMembership) model.working.push(key);
    modelMap.set(model.id, model);
  }
  for (const key of bindingMap.keys()) if (!scopeRows.has(key)) throw Error('Binding points outside input snapshot');

  const models = [...modelMap.values()].sort((a, b) => order(a.id, b.id));
  const calculated = selectRepresentatives(models.flatMap(model => model.working.map(key => {
    const row = scopeRows.get(key);
    return { ...row, modelId: model.id, frequency: { ...row.frequency, scope: key } };
  })));
  const calculatedById = new Map(calculated.map(row => [JSON.parse(row.key)[2], row]));
  const modelsByBucket = new Map();
  for (const model of models) {
    const key = bucketKey(model.familyId, model.language);
    const rows = modelsByBucket.get(key) ?? [];
    rows.push(model);
    modelsByBucket.set(key, rows);
  }
  const samples = [], families = [];
  for (const bucket of [...buckets.values()].sort((a, b) => order(bucketKey(a.familyId, a.language), bucketKey(b.familyId, b.language)))) {
    const working = bucket.scopes.filter(key => scopeRows.get(key).workingMembership).sort(order);
    const unassigned = working.filter(key => !answers.get(key)?.modelId).map(key => scopeRows.get(key));
    const localModels = modelsByBucket.get(bucketKey(bucket.familyId, bucket.language)) ?? [];
    for (const model of localModels) {
      const selected = calculatedById.get(model.id);
      model.readings.sort((a, b) => order(a.scope, b.scope));
      model.working.sort(order);
      model.possibleRepresentatives = selected?.alternatives ?? [];
      const winner = selected?.representative ?? null;
      const bestLower = winner ? F(scopeRows.get(winner))[0] : Math.max(0, ...model.working.map(key => F(scopeRows.get(key))[0]));
      model.pending = unassigned.filter(row => {
        const answer = answers.get(scopeKey(row.scope));
        return F(row)[1] >= bestLower && (!answer?.candidates?.length || answer.candidates.includes(model.component.id) ||
          answer.alternatives.some(path => !path.complete) || answer.blockers.length);
      }).map(row => scopeKey(row.scope)).sort(order);
      const readings = model.possibleRepresentatives.map(key => scopeRows.get(key));
      const lexemes = uniq(readings.map(row => row.scope.lexemeId));
      // Multiple verified senses of the same derivative have one lexical
      // rank. Use one scope only when its point-valued calculation is identical.
      const identicalPoints = readings.length > 1 && readings.every(row =>
        point(F(row)) && point(A(row)) && F(row)[0] === F(readings[0])[0] && A(row)[0] === A(readings[0])[0]);
      const interchangeable = lexemes.length === 1 && identicalPoints ? model.possibleRepresentatives[0] : null;
      model.representative = model.pending.length ? null : winner ?? interchangeable;
      model.representativeLexeme = !model.pending.length && lexemes.length === 1 ? lexemes[0] : null;
    }
    families.push({ familyId: bucket.familyId, language: bucket.language, kind: bucket.kind, working,
      linguistic: bucket.scopes.sort(order), unclassified: bucket.scopes.filter(key => !answers.get(key)?.modelId) });
    if (bucket.kind) samples.push(formSample(bucket, localModels, unassigned, scopeRows,
      sources.filter(source => source.language === bucket.language)));
  }
  const affixes = uniq(samples.filter(row => row.kind === 'affix').map(row => row.familyId)).map(familyId => {
    const local = samples.filter(row => row.kind === 'affix' && row.familyId === familyId);
    return { familyId, acceptance: local.some(row => row.status !== 'empty' && !row.support) ?
      { status: 'undetermined' } : local.every(row => row.status === 'empty') ? { status: 'unassessed' } : affixAcceptance(local.flatMap(row => row.support ? [row.support] : [])) };
  });

  const previousModels = new Map((previous?.models ?? []).map(row => [row.id, row]));
  const changes = models.flatMap(row => row.representative === (previousModels.get(row.id)?.representative ?? null) ? [] :
    [{ model: row.id, before: previousModels.get(row.id)?.representative ?? null, after: row.representative }]);
  const currentIds = new Set(models.map(row => row.id));
  for (const [id, row] of previousModels) {
    if (!currentIds.has(id) && row.representative) changes.push({ model: id, before: row.representative, after: null });
  }
  const reviews = [...answers].sort(([a], [b]) => order(a, b)).map(([scope, answer]) => ({ scope, ...answer }));
  const payload = { schema: 'interal-model-registry/1', graph: classifier.fingerprint, families, models, reviews, samples, affixes,
    discoveries, preservedWorking: [...scopeRows].filter(([, row]) => row.workingMembership).map(([key]) => key).sort(order) };
  const fingerprint = digest(payload);
  const history = previous?.fingerprint === fingerprint ? previous.history : [...(previous?.history ?? []),
    { previous: previous?.fingerprint ?? null, fingerprint, changes }];
  return { ...payload, fingerprint, history };
}
