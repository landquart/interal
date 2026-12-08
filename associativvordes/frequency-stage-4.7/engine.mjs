import { scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { stable } from '../lexical-identity-stage-4.2/identity.mjs';
import { makeRowLookup, loadSource, nfc, sha256 } from './sources.mjs';
import { scoreSources, validIpm } from './scoring.mjs';
import { normalizeSourceObservation } from './reconstruction.mjs';

const keyFor = (sourceId, lexemeId) => JSON.stringify([sourceId, lexemeId]);
const acceptedRelation = new Set(['canonical', 'reviewed_spelling_variant']);

function indexAttestations(attestations, lock) {
  const sources = new Map(lock.sources.map(row => [row.id, row]));
  const index = new Map();
  for (const row of attestations) {
    const source = sources.get(row.sourceId);
    if (!source || source.sha256 !== row.sourceSHA256 || source.language !== row.language ||
      !row.lexemeId || !row.lemma || !row.spelling || !row.pos || !row.locator || !row.provenance ||
      !/^\d+$/.test(row.rank) || !acceptedRelation.has(row.relation) ||
      (row.senseId !== null && !row.senseId) || !Array.isArray(row.ipm) || row.ipm.length !== 2 ||
      !row.ipm.every(validIpm) || row.ipm[0] > row.ipm[1]) {
      throw new Error('Invalid or stale corpus attestation for ' + row.sourceId);
    }
    const key = keyFor(row.sourceId, row.lexemeId);
    const group = index.get(key) ?? [];
    if (group.some(r => r.senseId === row.senseId && r.rank === row.rank)) {
      throw new Error('Duplicate corpus attestation');
    }
    group.push(row);
    index.set(key, group);
  }
  return index;
}

function observe(source, loaded, query, attestations, find) {
  const base = { sourceId: source.id, sourceSHA256: source.sha256, category: source.category,
    coverage: source.coverage, cutoffIpm: source.cutoffIpm };
  if (loaded.receipt.availability !== 'verified') {
    return { ...base, status: 'unavailable', ipm: [0, null], reason: loaded.receipt.reason, matches: [], evidence: [] };
  }
  const reviews = attestations.filter(row => nfc(row.lemma) === nfc(query.lemma) &&
    (row.senseId === null || row.senseId === query.senseId) &&
    (!query.pos || query.pos === row.pos) &&
    (row.relation !== 'canonical' || nfc(row.spelling) === nfc(query.lemma)));
  const matches = find([query.lemma, ...reviews.map(row => row.spelling)]);
  const evidence = reviews.map(review => {
    const row = matches.find(item => item.rank === review.rank && item.spelling === review.spelling);
    if (!row || row.ipm < review.ipm[1]) throw new Error('Attestation does not fit pinned corpus row');
    return { ...review, aggregateIpm: row.ipm };
  });
  const exact = matches.filter(row => row.match === 'exact');
  if (exact.length) {
    // Sense-tagged evidence proves presence of its lexeme. The lemma profile
    // remains lexical, so a sense allocation cannot narrow a lemma total.
    const lo = evidence.reduce((max, row) => Math.max(max, row.ipm[0]), 0);
    const hi = exact.reduce((total, row) => {
      const review = evidence.find(item => item.rank === row.rank && item.senseId === null);
      return total + (review?.ipm[1] ?? row.ipm);
    }, 0);
    const upper = matches.some(row => row.match !== 'exact') ? null : hi;
    const status = lo > 0 ? 'positive' : upper === 0 ? 'observed_zero' : 'identity_unresolved';
    return { ...base, status, ipm: [lo, upper], matches, evidence };
  }
  if (matches.length) return { ...base, status: 'identity_unresolved', ipm: [0, null], matches, evidence };
  if (source.coverage === 'full') return { ...base, status: 'observed_zero', ipm: [0, 0], matches, evidence };
  return { ...base, status: source.coverage === 'truncated' ? 'truncated_absence' : 'coverage_unknown',
    ipm: [0, source.cutoffIpm], matches, evidence };
}

export async function prepareFrequency({ lock, queries, attestations = [], directory, matchMode = 'scan', lookupStats = {}, sourceLoader = loadSource, reconstructionLoader = null }) {
  if (reconstructionLoader !== null && typeof reconstructionLoader !== 'function') throw Error('Invalid reconstruction loader');
  if (reconstructionLoader && attestations.length) throw Error('Legacy attestations must be explicitly migrated; reconstruction mode does not silently reinterpret them');
  const indexed = indexAttestations(attestations, lock);
  const receipts = [];
  const profiles = new Map();
  const observations = new Map(queries.map(query => [scopeKey(query), []]));
  if (observations.size !== queries.length) throw new Error('Duplicate membership scope');
  for (const source of lock.sources) {
    const local = queries.filter(query => query.language === source.language);
    if (reconstructionLoader) {
      const loaded = await reconstructionLoader(source, local, lookupStats);
      if (!loaded || loaded.receipt?.sourceId !== source.id || typeof loaded.lookup !== 'function') throw Error('Invalid reconstruction source receipt');
      receipts.push(loaded.receipt);
      for (const query of local) {
        observations.get(scopeKey(query)).push(normalizeSourceObservation(source, loaded.lookup(query)));
      }
      continue;
    }
    const reviews = query => indexed.get(keyFor(source.id, query.lexemeId)) ?? [];
    const forms = local.flatMap(query => [query.lemma, ...reviews(query).map(row => row.spelling)]);
    const loaded = await sourceLoader(source, forms, directory);
    const find = makeRowLookup(loaded.rows,{mode:matchMode,stats:lookupStats});
    receipts.push(loaded.receipt);
    for (const query of local) {
      observations.get(scopeKey(query)).push(observe(source, loaded, query, reviews(query), find));
    }
  }
  for (const query of queries) {
    const scope = scopeKey(query);
    const rows = observations.get(scope);
    const evidence = reconstructionLoader ? rows.filter(row => row.positiveProven).map(row => ({sourceId:row.sourceId, sourceSHA256:row.sourceSHA256, lexemeId:query.lexemeId, language:query.language, senseId:null, ipm:row.ipm, reconstructionStatus:row.reconstructionStatus, evidence:row.evidence, completenessProof:row.completenessProof ?? null})) : rows.flatMap(row => row.evidence.filter(item => item.ipm[0] > 0));
    const status = evidence.length ? 'confirmed' : rows.length && rows.every(row => row.ipm[1] === 0) ?
      'unconfirmed' : 'unknown';
    const receipt = { verifier: 'stage4.7', ...(reconstructionLoader ? { reconstruction: 'lemma-reconstruction/1', scoreIntervalKind: 'logical' } : {}), scope, status, evidence, observations: rows,
      frequencyScope: 'lexeme', ...scoreSources(lock.sources.filter(row => row.language === query.language), rows) };
    profiles.set(scope, { ...receipt, receiptSHA256: sha256(stable(receipt)) });
  }
  return { receipts, lookup: query => profiles.get(scopeKey(query)) };
}
