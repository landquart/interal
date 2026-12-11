import assert from 'node:assert/strict';
import { mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { normalizeFrequencyData } from '../associativvordes/js/frequency-loader.js';
import { extractFrequencyRecords } from '../scripts/lib/associative-index-core.mjs';
import { streamFrequencyRecords } from '../scripts/lib/frequency-record-stream.mjs';

const rows = { 2364: { frequency: 42.224147 }, 2365: { ipm: 0 }, 2366: { freq: 0.1, form: 2 } };
const expected = [['frequency', 42.224147], ['ipm', 0], ['freq', 0.1], ['form', 2]];
const pairs = records => records.map(r => [r.normalized, r.ipm]);
assert.deepEqual([...normalizeFrequencyData(rows)], expected);
assert.deepEqual(pairs(extractFrequencyRecords(rows)), expected);
const explicit = { 1: { lemma: 'test', frequency: 3 }, sample: { ipm: 4 } };
assert.deepEqual([...normalizeFrequencyData(explicit)], [['test', 3], ['sample', 4]]);
assert.deepEqual(pairs(extractFrequencyRecords(explicit)), [...normalizeFrequencyData(explicit)]);

const folder = await mkdtemp(join(tmpdir(), 'interal-lemma-'));
try {
  const filePath = join(folder, 'rows.json');
  await writeFile(filePath, JSON.stringify(rows));
  for (const format of ['legacy-json', 'ranked-word-ipm-object']) {
    const records = [];
    for await (const record of streamFrequencyRecords({ filePath, format })) records.push(record);
    assert.deepEqual(pairs(records), expected);
    assert.deepEqual(records.map(r => r.rank), [2364, 2365, 2366, 2366]);
  }
} finally {
  await rm(folder, { recursive: true });
}
