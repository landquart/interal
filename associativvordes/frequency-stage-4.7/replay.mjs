import { readFile, mkdir, writeFile, rename, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { run } from '../semantic-stage-4.6/development.mjs';
import { replayNative } from '../semantic-stage-4.6/native.mjs';
import { scopeKey, STATUS } from '../semantic-stage-4.6/engine.mjs';
import { BASE_CATEGORY_WEIGHTS } from '../js/config-frequency-sources.js';
import { normalizeWord, ipmToScore } from '../js/frequency-loader.js';
import { refreshFrequency } from './refresh.mjs';
import { readSourceLock } from './sources.mjs';

const readJson = async path => JSON.parse(await readFile(path, 'utf8'));
const count = rows => Object.fromEntries([...new Set(rows)].sort().map(key => [key, rows.filter(x => x === key).length]));

function legacySpellingScore(row) {
  const lemma = normalizeWord(row.scope.lemma);
  const groups = new Map();
  for (const observation of row.frequency.observations) {
    const bySpelling = new Map(observation.matches.map(item => [normalizeWord(item.spelling), item.ipm]));
    const hit = bySpelling.get(lemma) ?? bySpelling.get(lemma.normalize('NFD').replace(/[\u0300-\u036f]/g, ''));
    const ipm = hit ?? (observation.status === 'unavailable' || observation.coverage === 'truncated' ? null : 0);
    const group = groups.get(observation.category) ?? [];
    group.push(ipm);
    groups.set(observation.category, group);
  }
  if ([...groups.values()].some(ipm => ipm.includes(null))) return null;
  let total = 0, weight = 0;
  for (const [category, values] of groups) {
    const w = BASE_CATEGORY_WEIGHTS[category];
    weight += w;
    total += w * ipmToScore(values.reduce((sum, ipm) => sum + ipm, 0) / values.length);
  }
  return weight ? total / weight : null;
}

const { positionals, values } = parseArgs({ allowPositionals: true, options: {
  previous: { type: 'string' }, attestations: { type: 'string' }, sources: { type: 'string' },
  'no-attestations': { type: 'boolean' }, models: { type: 'string' }
} });
if (positionals.length !== 1) throw new Error('Provide a fresh output directory');

const previous = values.previous ? await readJson(values.previous) : null;
const linguistic = previous?.linguistic ?? [
  ...run().decisions,
  ...replayNative().decisions.map(row => row.decision)
];
const lock = await readSourceLock();
const defaultAttestations = new URL('./attestations.json', import.meta.url);
if (values.attestations && values['no-attestations']) throw new Error('Choose one attestation input');
const attestations = values['no-attestations'] ? [] : await readJson(values.attestations ?? defaultAttestations);
const modelAssignments = values.models ? await readJson(values.models) : undefined;
const snapshot = await refreshFrequency({ linguistic, lock, attestations, previous, modelAssignments, directory: values.sources });
const eligible = snapshot.decisions.filter(row => row.linguisticStatus === STATUS.admissible);
const excluded = snapshot.excluded.map(row => ({
  scope: row.scope,
  reason: 'positive_lexeme_ipm_unconfirmed',
  linguisticStatus: row.linguisticStatus,
  linguisticProof: {
    identity: row.identity.sources.map(source => source.id),
    morphology: row.morphologicalAnalysis.map(source => source.id),
    semantic: row.semantic.proofEdges.map(edge => edge.id)
  },
  frequencyReceipt: row.frequency.receiptSHA256,
  states: count(row.frequency.observations.map(observation => observation.status))
}));
const legacy = eligible.map(row => ({
  scope: scopeKey(row.scope),
  lemma: row.scope.lemma,
  language: row.scope.language,
  legacyF: legacySpellingScore(row),
  F: row.frequency.interval,
  lexicalHead: row.lexicalHead,
  status: row.frequency.status
}));
const observations = eligible.flatMap(row => row.frequency.observations);
const changes = previous?.snapshotSHA256 === snapshot.snapshotSHA256 ? [] : snapshot.history.at(-1)?.changes ?? [];
const report = {
  sourceRevision: lock.revision,
  decisionCount: linguistic.length,
  priorLinguisticDecisionStates: count(linguistic.map(row => row.status)),
  sources: snapshot.receipts,
  sourceCount: snapshot.receipts.length,
  verifiedSources: snapshot.receipts.filter(row => row.availability === 'verified').length,
  sourceRecords: snapshot.receipts.reduce((total, row) => total + (row.records ?? 0), 0),
  admissibleReadings: eligible.length,
  frequencyExcluded: excluded.length,
  confirmedFrequency: eligible.filter(row => row.frequency.status === 'confirmed').length,
  workingMemberships: eligible.filter(row => row.workingMembership).length,
  lackingLexicalHead: eligible.filter(row => !row.lexicalHead).length,
  restoration: {
    comparedTo: previous?.snapshotSHA256 ?? null,
    frequency: changes.filter(row => row.restoredFrequency).length,
    membership: changes.filter(row => row.restoredMembership).length
  },
  observationStates: count(observations.map(row => row.status)),
  exactPositiveSpellingRows: observations.filter(row => row.matches.some(match => match.match === 'exact' && match.ipm > 0)).length,
  readingsWithExactPositiveSpelling: eligible.filter(row => row.frequency.observations.some(observation =>
    observation.matches.some(match => match.match === 'exact' && match.ipm > 0))).length,
  legacyPointEstimates: legacy.filter(row => row.legacyF !== null).length,
  currentPointEstimates: legacy.filter(row => row.F[0] === row.F[1]).length,
  representatives: snapshot.representatives.length,
  affixFamilies: snapshot.affixes.length,
  snapshotSHA256: snapshot.snapshotSHA256
};
const output = positionals[0];
const staging = output + '.partial-' + process.pid;
await mkdir(staging);
try {
  for (const [name, data] of Object.entries({ snapshot, report, excluded, legacy })) {
    await writeFile(join(staging, name + '.json'), JSON.stringify(data, null, 2) + '\n', { flag: 'wx' });
  }
  await rename(staging, output);
} finally {
  await rm(staging, { recursive: true, force: true });
}
console.log(JSON.stringify({ ...report, sources: undefined }));
