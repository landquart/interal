#!/usr/bin/env node
// Validate the full static data transport independently of morphological semantics.
import assert from 'node:assert/strict';
import { readFile, stat } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';
import { join } from 'node:path';

const root = 'associativvordes/search-index';
const start = performance.now();
const parse = async path => JSON.parse(await readFile(join(root, path), 'utf8'));
const manifest = await parse('manifest.json');
assert.equal(manifest.version, '4');

const languages = {};
for (const [lang, meta] of Object.entries(manifest.languages)) {
  const row = { entries: 0, entry_blocks: 0, posting_keys: 0, posting_ids: 0, posting_buckets: 0, bytes: 0 };
  for (const block of meta.entry_blocks) {
    const json = await parse(block.file);
    assert.equal(block.first_id, row.entries, block.file);
    assert.equal(json.first_id, block.first_id, block.file);
    assert.equal(json.entries.length, block.entries, block.file);
    for (const entry of json.entries) {
      const [word, , , rank, score, sources] = entry;
      if (entry.length !== 6 || typeof word !== 'string' || !word ||
          (rank !== null && (!Number.isInteger(rank) || rank <= 0)) ||
          !Number.isFinite(score) || score < 0 || score > 100 ||
          !Array.isArray(sources) || sources.length === 0 ||
          sources.some(([id, ipm]) => !Number.isInteger(id) || id < 0 ||
            id >= meta.sources.length || !Number.isFinite(ipm) || ipm < 0)) {
        throw new Error(`Invalid entry in ${block.file}`);
      }
    }
    row.entries += block.entries;
    row.entry_blocks++;
    row.bytes += (await stat(join(root, block.file))).size;
  }
  assert.equal(row.entries, meta.entries, lang);
  for (const { template, buckets } of Object.values(meta.postings)) {
    assert.equal(new Set(buckets).size, buckets.length, template);
    for (const bucket of buckets) {
      const path = template.replace('{bucket}', bucket);
      const data = await parse(path);
      for (const [key, deltas] of Object.entries(data)) {
        assert.ok(Array.isArray(deltas) && deltas.length, path);
        let id = 0;
        for (const [index, delta] of deltas.entries()) {
          if (!Number.isInteger(delta) || delta < 0 || (index > 0 && delta === 0)) {
            throw new Error(`Invalid delta sequence for ${key} in ${path}`);
          }
          id += delta;
        }
        assert.ok(id < row.entries, `${path}, ${key}: out-of-range ID`);
        row.posting_ids += deltas.length;
        row.posting_keys++;
      }
      row.posting_buckets++;
      row.bytes += (await stat(join(root, path))).size;
    }
  }
  languages[lang] = row;
}
console.log(JSON.stringify({
  valid: true, language_count: Object.keys(languages).length, languages,
  peak_rss_kib: process.resourceUsage().maxRSS,
  elapsed_s: (performance.now() - start) / 1000,
}, null, 2));
