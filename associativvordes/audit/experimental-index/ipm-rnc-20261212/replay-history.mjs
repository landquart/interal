import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdir, readFile, rename, stat, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

assert.equal(process.argv.length, 3, 'Usage from repository root: node replay-history.mjs OUTPUT_DIR');
const out = resolve(process.argv[2]);
const moduleAt = path => import(pathToFileURL(resolve(path)));
const { CATEGORY_ORDER, LANGUAGE_SOURCES } = await moduleAt('associativvordes/js/config-frequency-sources.js');
const { normalizeLanguageSource } = await moduleAt('associativvordes/js/language-source-descriptor.js');
const { streamFrequencyRecords } = await moduleAt('scripts/lib/frequency-record-stream.mjs');

const baselineDir = 'associativvordes/audit/experimental-index';
const queueDir = join(baselineDir, 'ipm-source-repair-results/final-source-lock-audit-20261211');
const anchor = JSON.parse(await readFile(join(baselineDir, 'ipm-aggregate-regression-verified-20261211.json'), 'utf8'));
assert.equal(anchor.historical_commit, 'e924caed1e6944ef286ecb15d41b916214033267');

const roster = new Map(), queueCounts = {};
for (const [source, expected] of [['rnc', 620], ['lexique383', 106], ['lexik', 5], ['ruwac', 5]]) {
  const entries = (await readFile(join(queueDir, source+'-acquisition.jsonl'), 'utf8')).trim().split('\n').map(line => JSON.parse(line));
  queueCounts[source] = entries.length;
  assert.equal(entries.length, expected, source);
  assert.equal(new Set(entries.map(row => row.lexeme_id)).size, expected, source);
  if (source === 'rnc' || source === 'lexique383') {
    for (const row of entries) {
      assert(!roster.has(row.lexeme_id), row.lexeme_id);
      roster.set(row.lexeme_id, { language: row.language, word: row.recorded_scope.recorded_word, source });
    }
  }
}
assert.equal(roster.size, 726);
assert.equal(anchor.rows.length, roster.size);
const exactKey = word => word.trim().toLowerCase().normalize('NFC');
const fallbackKey = word => exactKey(word).normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const inquiries = new Map();
for (const row of anchor.rows) {
  const item = roster.get(row.lexeme_id);
  assert(item, row.lexeme_id);
  assert.deepEqual([item.language, item.word], [row.language, row.recorded_word], row.lexeme_id);
  assert(!inquiries.has(row.lexeme_id), row.lexeme_id);
  inquiries.set(row.lexeme_id, { row, values: new Map() });
}

const pinned = new Map(anchor.summary.flatMap(g => g.sources.map(s => [s.path, { ...s, language: g.language }])));
const configured = Object.entries(LANGUAGE_SOURCES).flatMap(([language, entries]) =>
  CATEGORY_ORDER.flatMap(category => (entries[category] || []).map(source => {
    const { sourceId, fileName } = normalizeLanguageSource(category, source);
    return { language, category, sourceId, path: `associativvordes/frequency lists/${language}/${fileName}` };
  })));
assert.equal(configured.length, 23);
assert.equal(new Set(configured.map(x => x.path)).size, configured.length);
const sources = [...configured.map(x => ({ ...x, configured: true })),
  ...[...pinned.values()].filter(x => !configured.some(c => c.path === x.path)).map(x => ({
    ...x, sourceId: x.category + '/' + x.path.split('/').at(-1), configured: false,
  }))];
const sourceChecksums = [];
for (const s of sources) {
  const sha256 = createHash('sha256'), sha1 = createHash('sha1');
  const { size } = await stat(s.path);
  sha1.update('blob '+size+'\0');
  let readBytes = 0;
  for await (const chunk of createReadStream(s.path)) { sha1.update(chunk); sha256.update(chunk); readBytes += chunk.length; }
  assert.equal(readBytes, size, s.path);
  const gitBlob = sha1.digest('hex');
  const pin = pinned.get(s.path);
  if (pin) assert.equal(gitBlob, pin.identical_git_blob, s.path);
  const targets = pin ? [...inquiries.values()].filter(x => x.row.language === s.language) : [];
  const wanted = new Set(targets.flatMap(({ row }) => [exactKey(row.recorded_word), fallbackKey(row.recorded_word)]));
  const exact = new Map();
  let searchableRows = 0;
  for await (const record of streamFrequencyRecords({ filePath: s.path, sourceId: s.sourceId, format: 'ranked-word-ipm-object' })) {
    searchableRows++;
    if (wanted.has(record.normalized)) exact.set(record.normalized, record.ipm);
  }
  assert(searchableRows > 0, s.path);
  for (const { row, values } of targets) {
    const word = row.recorded_word;
    const strict = exact.get(exactKey(word)) ?? null;
    const historical = strict > 0 ? strict : (exact.get(fallbackKey(word)) || null);
    values.set(s.path, { strict, historical });
  }
  sourceChecksums.push({ ...s, git_blob: gitBlob, sha256: sha256.digest('hex'), size_bytes: size,
    searchable_rows: searchableRows, historical_baseline: Boolean(pin) });
}
assert.equal(sourceChecksums.filter(s => s.historical_baseline).length, 7);

// Historical replay of the pinned RU/FR descriptors: all three categories had equal 0.30 base
// weights, no explicit cutoff, and only minNN/topNN filenames signalled unknown rather than zero.
// Lower-bound replay is the corrected algorithm on the *same* seven pinned bytes, not current corpus data.
function weightedValues(values, minValues) {
  const weight = 0.30 / (0.30 + 0.30 + 0.30);
  const categoryMean = xs => xs.reduce((sum, x) => sum + x, 0) / xs.length;
  const old = values.some(xs => xs.includes(null)) ? null : values.reduce((sum, xs) => sum + weight * categoryMean(xs), 0);
  const min = minValues.reduce((sum, xs) => sum + weight * categoryMean(xs.map(x => x ?? 0)), 0);
  return { old, min };
}
const close = (x, y, id) => assert(x === y || (typeof x === 'number' && typeof y === 'number' && Math.abs(x-y) < 1e-8), `${id}: ${x} != ${y}`);
const rows = [];
for (const group of anchor.summary) {
  const start = rows.length;
  for (const { row, values } of inquiries.values()) {
    if (row.language !== group.language) continue;
    const observations = group.sources.map((s, i) => {
      const o = values.get(s.path);
      close(o.strict, row.source_ipm[i], row.lexeme_id+':'+s.path);
      return { path: s.path, category: s.category, observed_ipm: o.strict,
        historical_input_ipm: o.historical ?? (/min\d+|top\d+/i.test(s.path.split('/').at(-1)) ? null : 0) };
    });
    const categoryRows = ['subtitles', 'normative', 'web'].map(c => observations.filter(o => o.category === c));
    assert(categoryRows.every(bucket => bucket.length));
    const { old, min } = weightedValues(categoryRows.map(xs => xs.map(x => x.historical_input_ipm)), categoryRows.map(xs => xs.map(x => x.observed_ipm)));
    close(old, row.historical_combined_ipm, row.lexeme_id);
    close(min, row.combined_ipm_interval.min, row.lexeme_id);
    assert(observations.some(o => o.observed_ipm === null), row.lexeme_id);
    assert.equal(row.combined_ipm_interval.max, null);
    rows.push({ lexeme_id: row.lexeme_id, language: row.language, recorded_word: row.recorded_word, queue_source: roster.get(row.lexeme_id).source,
      historical_combined_ipm: old, corrected_same_source_combined_ipm: null, corrected_same_source_ipm_interval: { min, max: null },
      status: min > 0 ? 'positive_lower_bound_only' : 'no_positive_observation_open_upper', observations });
  }
  const subset = rows.slice(start);
  assert.equal(subset.length, group.lexemes);
  assert.equal(subset.filter(r => r.historical_combined_ipm > 0).length, group.historical_positive_to_null);
  assert.equal(subset.filter(r => r.corrected_same_source_ipm_interval.min > 0).length, group.positive_lower_bound);
}
const totals = {
  source_queue_entries: Object.values(queueCounts).reduce((a,b) => a+b, 0),
  lexemes: rows.length, historical_positive_to_null: rows.filter(r => r.historical_combined_ipm > 0).length,
  positive_lower_bound: rows.filter(r => r.corrected_same_source_ipm_interval.min > 0).length,
  all_sources_unobserved: rows.filter(r => r.status === 'no_positive_observation_open_upper').length,
  exact_aggregate_unknown: rows.filter(r => r.corrected_same_source_combined_ipm === null).length,
};
assert.deepEqual(totals, { source_queue_entries: 736, lexemes: 726, historical_positive_to_null: 456,
  positive_lower_bound: 575, all_sources_unobserved: 151, exact_aggregate_unknown: 726 });
const controls = { 'et11:lexeme:10012':'0.062255', 'et11:lexeme:10178':'1.046856', 'et11:lexeme:10377':'0.149808', 'et11:lexeme:10378':'0.279689' };
for (const [id, expected] of Object.entries(controls)) {
  const row = rows.find(r => r.lexeme_id === id);
  assert.equal(row.historical_combined_ipm.toFixed(6), expected, id);
  assert.equal(row.corrected_same_source_ipm_interval.min.toFixed(6), expected, id);
}
const receipt = {
  schema: 'interal-ipm-pinned-history-v1',
  status: 'verified_historical_regression_not_new_frequency_data',
  historical_commit: anchor.historical_commit,
  scope: 'Pinned seven original source tables only for lexical results; other configured sources are checked for successful full streaming and checksummed. Unknown is not zero or a new estimate. This file must not drive modern data or representative selection.',
  queue_counts: queueCounts, totals, controls, source_checksums: sourceChecksums, rows,
};
await mkdir(out, { recursive: true });
const staging = join(out, `history.json.${process.pid}.tmp`);
await writeFile(staging, JSON.stringify(receipt, null, 2)+'\n');
await rename(staging, join(out, 'history.json'));
console.log(JSON.stringify({ history: join(out,'history.json'), ...totals }));
