import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { LANGUAGE_SOURCES } from '../associativvordes/js/config-frequency-sources.js';

const base = 'associativvordes/';
const path = base + 'frequency lists/ru/observations/rnc-main-20261211.targeted-ipm6.json';
const data = JSON.parse(await readFile(path, 'utf8'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const ledgerBytes = await readFile(data.input_ledger.path);
assert.equal(hash(ledgerBytes), data.input_ledger.sha256);
const requests = new Map(ledgerBytes.toString('utf8').trim().split('\n').map(line => {
  const row = JSON.parse(line);
  return [row.lexeme_id, row];
}));
assert.equal(requests.size, 620);
assert.equal(data.requested_records, requests.size);
assert.equal(data.source.tokens, 426191860);
assert.equal(data.source.complete, false);
assert.equal(data.source.historical_source_id, 'ru/' + LANGUAGE_SOURCES.ru.normative[0]);
assert.equal(hash(await readFile(base + 'frequency lists/' + data.source.historical_source_id)),
  data.source.historical_source_sha256);
const lock = JSON.parse(await readFile(base + 'frequency-stage-4.7/source-lock.json', 'utf8'));
assert.equal(lock.sources.length, 23);
assert.ok(!lock.sources.some(s => s.id === data.source.id));
assert.ok(!JSON.stringify(LANGUAGE_SOURCES).includes(data.source.id));

const ids = new Set(), heads = new Set();
const batches = new Map();
let positive = 0, positiveIds = 0, total = 0;
for (const row of data.observations) {
  assert.ok(!heads.has(row.word), 'unique queried head');
  heads.add(row.word);
  assert.ok(Number.isSafeInteger(row.count) && row.count >= 0);
  // Exact, integer half-up rounding at six decimal places.
  const n = BigInt(row.count), den = BigInt(data.source.tokens);
  const rounded = (2n * n * 1000000000000n + den) / (2n * den);
  assert.equal(row.ipm, Number(rounded) / 1000000);
  assert.equal(row.observed_state, row.count > 0 ? 'positive' : 'no_occurrences_returned');
  assert.ok(row.lexemes.length > 0);
  assert.equal(row.word.replaceAll('ё', 'е'), row.returned_head.replaceAll('ё', 'е'));
  for (const lexeme of row.lexemes) {
    assert.ok(!ids.has(lexeme.lexeme_id), 'unique lexical record');
    ids.add(lexeme.lexeme_id);
    const request = requests.get(lexeme.lexeme_id);
    assert.ok(request);
    assert.equal(request.recorded_word, lexeme.recorded_word);
    if (row.scope === 'exact_phrase') {
      assert.equal(row.word, 'альтер эго');
      assert.equal(row.count, 99);
      assert.deepEqual(request.registered_heads, []);
      assert.equal(row.hyphenated_variant.count, 0);
    } else {
      assert.equal(row.scope, 'lemma');
      assert.deepEqual(request.registered_heads, [row.word]);
    }
  }
  if (!batches.has(row.query_batch)) batches.set(row.query_batch, []);
  batches.get(row.query_batch).push(row);
  total += row.count;
  if (row.count > 0) {
    positive++;
    positiveIds += row.lexemes.length;
  }
}
assert.equal(ids.size, 620);
assert.equal(heads.size, 567);
assert.equal(data.distinct_queries, heads.size);
assert.equal(data.positive_queries, positive);
assert.equal(positive, 488);
assert.equal(data.positive_lexeme_records, positiveIds);
assert.equal(positiveIds, 531);
assert.equal(total, 28576);
assert.equal(data.batches.length, 12);
for (const batch of data.batches) {
  const rows = batches.get(batch.batch);
  assert.equal(batch.queried_heads, rows.length);
  assert.equal(batch.query, rows.map(r => r.word).join('|'));
  assert.equal(batch.returned_count_sum, rows.reduce((n, r) => n + r.count, 0));
}
console.log('620 lexical IDs, 567 queries, 531 positive records; source-specific counts, IPM and source-lock isolation passed.');
