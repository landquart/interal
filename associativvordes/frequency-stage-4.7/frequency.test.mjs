import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { scopeKey, STATUS } from '../semantic-stage-4.6/engine.mjs';
import { prepareFrequency } from './engine.mjs';
import { refreshFrequency } from './refresh.mjs';
import { affixAcceptance, affixSupport, scoreSources } from './scoring.mjs';
import { sha256 } from './sources.mjs';

async function files(t, specifications) {
  const directory = await mkdtemp(join(tmpdir(), 'interal-frequency-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  await mkdir(join(directory, 'en'));
  const sources = [];
  for (const [name, category, coverage, cutoffIpm, rows] of specifications) {
    const id = 'en/' + name + '.json';
    const bytes = JSON.stringify(Object.fromEntries(rows.map(([lemma, ipm], index) => [index + 1, { [lemma]: ipm }])));
    sources.push({ id, category, language: 'en', coverage, cutoffIpm, bytes: Buffer.byteLength(bytes),
      sha256: sha256(bytes), records: rows.length });
    await writeFile(join(directory, id), bytes);
  }
  return { lock: { sources }, directory };
}

const query = (lemma, lexemeId = lemma, senseId = lexemeId + ':sense') =>
  ({ language: 'en', lemma, lexemeId, senseId, elementId: 'element', familyId: 'family', nationalForm: 'root' });
const attest = (q, source, ipm, options = {}) => ({
  sourceId: source.id, sourceSHA256: source.sha256, language: q.language, lemma: q.lemma, spelling: q.lemma,
  lexemeId: q.lexemeId, senseId: null, pos: 'NOUN', rank: '1', relation: 'canonical',
  locator: 'fixture row', provenance: 'fixture only', ipm: [ipm, ipm], ...options
});

const almost = (a, b) => assert.ok(Math.abs(a - b) < 1e-10, '' + a + ' vs ' + b);
const logarithm = x => Math.min(1, Math.log10(1 + x) / Math.log10(301)) * 100;

test('mean IPM precedes logarithm, missing categories renormalize, unknown source retains weight', () => {
  const sources = [
    { id: 'a', language: 'en', category: 'subtitles' },
    { id: 'b', language: 'en', category: 'subtitles' },
    { id: 'c', language: 'en', category: 'normative' },
    { id: 'd', language: 'en', category: 'mixed' }
  ];
  const rows = [[0, 0], [200, 200], [0.000001, 0.000001], [300.1, 300.1]]
    .map((ipm, i) => ({ sourceId: sources[i].id, ipm }));
  const r = scoreSources(sources, rows);
  const F = (3 * logarithm(100) + 3 * logarithm(0.000001) + 100) / 7;
  almost(r.interval[0], F);
  assert.equal(r.nominal, r.interval[0]);
  assert.ok(r.categories.normative.F[0] > 0);
  assert.deepEqual(r.categories.mixed.F, [100, 100]);
  rows[1].ipm = [0, null];
  const unknown = scoreSources(sources, rows);
  almost(unknown.interval[0], (3 * logarithm(0.000001) + 100) / 7);
  almost(unknown.interval[1], (3 * logarithm(0.000001) + 400) / 7);
  assert.equal(unknown.nominal, null);
  assert.throws(() => scoreSources(sources, rows.slice(1)));
});

test('positive IPM, true zero, truncated absence and unavailable bytes remain distinct', async t => {
  const data = await files(t, [
    ['complete', 'subtitles', 'full', null, [['rootword', 0.000001], ['zero', 0]]],
    ['cut', 'web', 'truncated', 0.08, [['other', 3]]],
    ['missing', 'mixed', 'full', null, [['rootword', 7]]],
    ['invalid', 'normative', 'full', null, [['rootword', 13]]]
  ]);
  const [complete, , missing, invalid] = data.lock.sources;
  await rm(join(data.directory, missing.id));
  await writeFile(join(data.directory, invalid.id), 'different');
  const q = query('rootword');
  const result = await prepareFrequency({ ...data, queries: [q, query('zero'), query('absent')],
    attestations: [attest(q, complete, 0.000001)] });
  assert.equal(result.lookup(q).status, 'confirmed');
  assert.deepEqual(result.lookup(q).observations.map(row => row.status),
    ['positive', 'truncated_absence', 'unavailable', 'unavailable']);
  assert.deepEqual(result.lookup(q).observations[1].ipm, [0, 0.08]);
  assert.deepEqual(result.lookup(query('absent')).observations[0].ipm, [0, 0]);
  assert.deepEqual(result.lookup(query('zero')).observations[0].ipm, [0, 0]);
  assert.equal(result.lookup(query('absent')).status, 'unknown');
  assert.equal(result.receipts.at(-1).reason, 'checksum_mismatch');
  assert.equal(result.lookup({ ...q, language: 'fr' }), undefined);
});

test('exact canonical linkage, curated variants, POS and homonyms are scoped', async t => {
  const data = await files(t, [['all', 'normative', 'full', null,
    [['son', 23], ['sonnet', 17], ['resumé', 9], ['resume', 6], ['Son', 4]]]]);
  const [src] = data.lock.sources;
  const noun = { ...query('son', 'noun'), pos: 'NOUN' };
  const verb = { ...query('son', 'verb'), pos: 'VERB' };
  const accented = query('résumé');
  const evidence = [attest(noun, src, 2, { senseId: noun.senseId }),
    attest(verb, src, 1),
    attest(accented, src, 9, { relation: 'reviewed_spelling_variant', spelling: 'resumé', rank: '3' })];
  const differentSense = { ...noun, senseId: 'another' };
  const derived = query('sonnets');
  const res = await prepareFrequency({ ...data, queries: [noun, verb, accented, differentSense, derived],
    attestations: evidence });
  assert.equal(res.lookup(noun).observations[0].ipm[0], 2);
  assert.equal(res.lookup(verb).status, 'unknown');
  assert.equal(res.lookup(differentSense).status, 'unknown');
  assert.equal(res.lookup(accented).status, 'confirmed');
  assert.deepEqual(res.lookup(accented).observations[0].matches.map(r => r.spelling), ['resumé', 'resume']);
  assert.equal(res.lookup(derived).status, 'unconfirmed');
  await assert.rejects(prepareFrequency({ ...data, queries: [noun], attestations: [attest(noun, src, 50)] }),
    /does not fit/);
});

function accepted(q, modelId = 'm1') {
  return { scope: q, lexemeId: q.lexemeId, senseId: q.senseId, lexicalHead: 'confirmed head',
    linguisticStatus: STATUS.admissible, establishesLinguisticMembership: true, workingMembership: false,
    frequency: { status: 'not_evaluated' }, modelId };
}

test('adding a source restores a candidate, updates models and retains linguistic state and history', async t => {
  const q = query('animation'), other = query('animator');
  const data = await files(t, [
    ['old', 'normative', 'full', null, [['animator', 1]]],
    ['new', 'normative', 'full', null, [['animation', 19]]]
  ]);
  const [old, added] = data.lock.sources;
  const linguistic = [accepted(q), accepted(other), { ...accepted(query('rejected')), linguisticStatus: STATUS.negative }];
  const firstEvidence = attest(other, old, 1);
  const first = await refreshFrequency({ ...data, lock: { sources: [old] }, linguistic, attestations: [firstEvidence] });
  assert.equal(first.excluded.length, 1);
  assert.equal(first.excluded[0].linguisticStatus, STATUS.admissible);
  assert.equal(first.representatives[0].representative, scopeKey(other));
  const options = { ...data, linguistic, attestations: [firstEvidence, attest(q, added, 19)] };
  const second = await refreshFrequency({ ...options, previous: first });
  assert.equal(second.excluded.length, 0);
  assert.equal(second.history.at(-1).changes.filter(row => row.restoredMembership).length, 1);
  assert.equal(second.representatives[0].representative, scopeKey(q));
  assert.equal(second.decisions[2].linguisticStatus, STATUS.negative);
  const retry = await refreshFrequency({ ...options, previous: second });
  assert.equal(retry.snapshotSHA256, second.snapshotSHA256);
  assert.deepEqual(retry.history, second.history);
});

test('affixes sum per source, deduplicate a lemma, and preserve the acceptance interval', () => {
  const sources = [{ id: 'a', language: 'en', category: 'normative' }, { id: 'b', language: 'en', category: 'normative' }];
  const rep = (q, m, values) => ({ ...accepted(q, m), workingMembership: true, frequency: {
    status: 'confirmed', observations: values.map((ipm, i) => ({ ipm, sourceId: sources[i].id }))
  } });
  const a = rep(query('word'), 'm1', [[0.5, 0.5], [1, 2]]);
  const b = rep(query('other'), 'm2', [[1, 1], [4, 4]]);
  const r = affixSupport(sources, [a, a, b]);
  assert.equal(r.models, 2);
  assert.deepEqual(r.observations.map(row => row.ipm), [[1.5, 1.5], [5, 6]]);
  assert.deepEqual(r.weightedIpm, [3.25, 3.75]);
  almost(r.interval[0], logarithm(3.25));
  almost(r.interval[1], logarithm(3.75));
  assert.equal(affixAcceptance([r, { ...r, language: 'fr' }, { ...r, language: 'it' }]).status, 'accepted');
  assert.equal(affixAcceptance([r, { ...r, language: 'fr', weightedIpm: [2, 4] }, { ...r, language: 'it' }]).status, 'undetermined');
  assert.throws(() => affixSupport(sources, [a, { ...b, modelId: 'm1' }]));
});
