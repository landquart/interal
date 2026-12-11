import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { getFrequencyProfile, clearFrequencyCacheForTests, ipmToScore } from '../associativvordes/js/frequency-loader.js';
import { compileIndexFrequencyProfile, validIndexFrequency } from '../associativvordes/js/index-frequency-profile.js';
import { buildSearchForm } from '../associativvordes/js/search-normalizer.js';

assert.equal(ipmToScore('10'), ipmToScore(10));
assert.ok(ipmToScore(1e-18) > 0);
assert.equal(ipmToScore(0), 0);
for (const missing of [null, undefined, false, '', ' ', -1, NaN]) assert.equal(ipmToScore(missing), null);

const savedFetch = globalThis.fetch;
try {
  // Read the three actual source tables. NFC composition must work, while
  // matching by a stripped search key would import the wrong observation.
  globalThis.fetch = async url => ({
    ok: true, json: async () => JSON.parse(await readFile('associativvordes/' + decodeURIComponent(url), 'utf8'))
  });
  const all = await getFrequencyProfile('ru', 'все');
  const everything = await getFrequencyProfile('ru', 'все\u0308');
  assert.equal(all.category_breakdown.normative.ipm_values[0], 3788.775324);
  assert.equal(everything.category_breakdown.normative.ipm_values[0], null);
  assert.equal(everything.category_breakdown.web.ipm_values[0], 0.129026);
  assert.equal(everything.frequency_score, null);
  assert.ok(everything.combined_ipm_interval.min > 0);
  assert.equal(everything.combined_ipm_interval.max, null);
  assert.equal((await getFrequencyProfile('ru', 'найм')).category_breakdown.subtitles.ipm_values[0], null);
  assert.equal((await getFrequencyProfile('ru', 'наим')).category_breakdown.subtitles.ipm_values[0], 0.47076);

  globalThis.fetch = async () => ({ ok: true, json: async () => ({ tache: 500 }) });
  assert.equal(buildSearchForm('tâche'), buildSearchForm('tache'));
  assert.equal((await getFrequencyProfile('fr', 'tâche')).combined_ipm, null);
  for (const language of ['es', 'unknown']) {
    const direct = await getFrequencyProfile(language, 'tache');
    const ids = Object.values(direct.category_breakdown).flatMap(d => d.source_ids);
    const indexed = compileIndexFrequencyProfile(language, ids)(Object.fromEntries(ids.map(id => [id, 500])));
    assert.equal(direct.frequency_score, indexed.frequency_score);
    assert.deepEqual(direct.frequency_interval, indexed.frequency_interval);
    assert.ok(validIndexFrequency(direct.frequency_score, direct.frequency_interval));
  }
} finally {
  globalThis.fetch = savedFetch;
  clearFrequencyCacheForTests();
}
