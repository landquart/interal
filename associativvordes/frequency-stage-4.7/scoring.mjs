import { BASE_CATEGORY_WEIGHTS } from '../js/config-frequency-sources.js';
import {
  ASSOCIATIVE_AFFIX_MAX_WORDS, ASSOCIATIVE_AFFIX_MIN_IPM, ASSOCIATIVE_AFFIX_THRESHOLD
} from '../../shared/associative-affix-calculation.mjs';
import { CONTROL_LANGUAGE_DEMOGRAPHICS } from '../../shared/control-language-demographics.mjs';

export const validIpm = value => Number.isFinite(value) && value >= 0;
export const scoreIpm = ipm => ipm === null ? 100 : Math.min(100, Math.log1p(ipm) / Math.log(301) * 100);
const addUpper = (a, b) => a === null || b === null ? null : a + b;
const sum = intervals => intervals.reduce(([lo, hi], [a, b]) => [lo + a, addUpper(hi, b)], [0, 0]);
const scale = ([lo, hi], weight) => [lo * weight, hi === null ? null : hi * weight];
const nominal = ([lo, hi]) => lo === hi ? lo : null;

export function scoreSources(sources, observations) {
  const groups = new Map();
  const bySource = new Map(observations.map(row => [row.sourceId, row]));
  if (new Set(sources.map(source=>source.id)).size!==sources.length || sources.some(source=>!Object.hasOwn(BASE_CATEGORY_WEIGHTS,source.category)) ||
    bySource.size !== observations.length || bySource.size !== sources.length ||
    sources.some(source => !bySource.has(source.id)) || new Set(sources.map(source => source.language)).size > 1) {
    throw new Error('Exactly one observation per approved source in one language is required');
  }
  for (const { id, category } of sources) {
    const row = bySource.get(id);
    if(!Array.isArray(row.ipm)||row.ipm.length!==2)throw Error('IPM interval must have two endpoints');
    const [lo, hi] = row.ipm;
    if (!validIpm(lo) || (hi !== null && (!validIpm(hi) || hi < lo))) throw new Error('Invalid IPM bounds');
    const group = groups.get(category) ?? [];
    group.push(row);
    groups.set(category, group);
  }
  if (!groups.size) return { interval: [0, 100], nominal: null, weightedIpm: [0, null], categories: {} };
  const total = [...groups.keys()].reduce((value, category) => value + BASE_CATEGORY_WEIGHTS[category], 0);
  const categories = Object.fromEntries([...groups].map(([category, rows]) => {
    const averageIpm = scale(sum(rows.map(row => row.ipm)), 1 / rows.length);
    return [category, {
      weight: BASE_CATEGORY_WEIGHTS[category] / total,
      sourceIds: rows.map(row => row.sourceId),
      averageIpm,
      F: averageIpm.map(scoreIpm)
    }];
  }));
  const breakdown = Object.values(categories);
  const interval = sum(breakdown.map(row => scale(row.F, row.weight))).map(value => Math.min(100, value));
  return { interval, nominal: nominal(interval), weightedIpm: sum(breakdown.map(row => scale(row.averageIpm, row.weight))), categories };
}

export function selectRepresentatives(entries) {
  const groups = new Map();
  for (const entry of entries) {
    if (!entry.workingMembership || !entry.modelId) continue;
    const key = JSON.stringify([entry.scope.familyId, entry.scope.language, entry.modelId]);
    const pool = groups.get(key) ?? [];
    pool.push(entry);
    groups.set(key, pool);
  }
  return [...groups].map(([key, pool]) => {
    const floor = Math.max(...pool.map(row => row.frequency.interval[0]));
    const alternatives = pool.filter(row => row.frequency.interval[1] >= floor).map(row => row.frequency.scope).sort();
    return { key, alternatives, representative: alternatives.length === 1 ? alternatives[0] : null };
  }).sort((a, b) => a.key < b.key ? -1 : a.key > b.key ? 1 : 0);
}

export function affixSupport(sources, representatives) {
  const unique = new Map();
  const models = new Set();
  for (const row of representatives) {
    const { scope, frequency, modelId } = row;
    if (!row.workingMembership || !modelId || frequency.status !== 'confirmed' ||
      scope.language !== sources[0]?.language || scope.familyId !== representatives[0]?.scope.familyId) {
      throw new Error('Affix support requires confirmed representatives of one family and language');
    }
    const previous = unique.get(scope.lexemeId);
    if (previous) {
      if (previous.modelId !== modelId || JSON.stringify(previous.frequency.observations.map(o => o.ipm)) !==
        JSON.stringify(frequency.observations.map(o => o.ipm))) throw new Error('Resolve duplicate lemma evidence before summing');
      continue;
    }
    if (models.has(modelId)) throw new Error('Choose one representative per model before summing');
    models.add(modelId);
    unique.set(scope.lexemeId, row);
  }
  if (unique.size > ASSOCIATIVE_AFFIX_MAX_WORDS) throw new Error('Resolve the five most frequent affix models first');
  const observations = sources.map(source => ({
    sourceId: source.id,
    ipm: sum([...unique.values()].map(({ frequency }) => {
      const row = frequency.observations.find(row => row.sourceId === source.id);
      if (!row) throw new Error('Affix representative lacks source observation');
      return row.ipm;
    }))
  }));
  return { ...scoreSources(sources, observations), language: sources[0]?.language, observations, models: unique.size };
}

export function affixAcceptance(languages) {
  const supported = languages.filter(row => row.models > 0);
  if (new Set(supported.map(row => row.language)).size !== supported.length) throw new Error('Duplicate affix language');
  const demographics = supported.map(row => CONTROL_LANGUAGE_DEMOGRAPHICS[row.language]);
  const speakers = demographics.reduce((total, row) => total + row.speakers, 0);
  const allSpeakers = Object.values(CONTROL_LANGUAGE_DEMOGRAPHICS).reduce((total, row) => total + row.speakers, 0);
  const groups = new Set(demographics.map(row => row.group)).size;
  const Fa = speakers ? sum(supported.map((row, i) => scale(row.interval, demographics[i].speakers / speakers))) : null;
  const failsIPM = supported.some(row => row.weightedIpm[1] !== null && row.weightedIpm[1] < ASSOCIATIVE_AFFIX_MIN_IPM);
  const passesIPM = supported.every(row => row.weightedIpm[0] >= ASSOCIATIVE_AFFIX_MIN_IPM);
  const rejected = supported.length < 3 || groups < 2 || failsIPM || Fa[1] < ASSOCIATIVE_AFFIX_THRESHOLD;
  return { Fa, coverage: speakers / allSpeakers, groups, representedLanguages: supported.length,
    status: rejected ? 'below_requirements' : passesIPM && Fa[0] >= ASSOCIATIVE_AFFIX_THRESHOLD ? 'accepted' : 'undetermined' };
}

export function rankRootModels(models, byScope) {
  const pools = new Map();
  for (const model of models) {
    const choices = model.alternatives.map(scope => byScope.get(scope));
    const { scope } = choices[0];
    if (choices[0].elementKind === 'affix') continue;
    const poolKey = JSON.stringify([scope.familyId, scope.language]);
    const pool = pools.get(poolKey) ?? [];
    const intervals = choices.map(row => row.association?.P ?? [0, row.frequency.interval[1]]);
    pool.push({ model: model.key, alternatives: model.alternatives,
      P: [Math.min(...intervals.map(value => value[0])), Math.max(...intervals.map(value => value[1]))] });
    pools.set(poolKey, pool);
  }
  return [...pools].map(([key, pool]) => {
    const feasible = limit => pool.filter(entry =>
      pool.filter(other => other.P[0] > entry.P[1]).length < limit).map(entry => entry.model);
    return { key, models: pool, possibleTopFive: feasible(5), possibleBest: feasible(1),
      bestP: [Math.max(...pool.map(row => row.P[0])), Math.max(...pool.map(row => row.P[1]))] };
  });
}
