import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  createEmptyAssociativeState, compactAssociativeState, restoreAssociativeState, updateCandidate
} from '../associativvordes/js/associative-state.js';
import { getFrequencyProfile, clearFrequencyCacheForTests } from '../associativvordes/js/frequency-loader.js';
import { renderCandidateEvidenceDetails } from '../associativvordes/js/render-results.js';
import { candidateFrequencyScore } from '../associativvordes/js/candidate-model-family.js';

const originalFetch = globalThis.fetch;
const roundTrip = state => restoreAssociativeState(JSON.parse(JSON.stringify(compactAssociativeState(state)))).state;
try {
  globalThis.fetch = async url => ({
    ok: true, json: async () => JSON.parse(await readFile('associativvordes/' + decodeURIComponent(url), 'utf8'))
  });
  const state = createEmptyAssociativeState();
  const water = await getFrequencyProfile('ru', 'вода');
  const partial = await getFrequencyProfile('ru', 'ректификация');
  assert.ok(water.frequency_score > 99);
  assert.equal(partial.frequency_score, null);
  const old = { id: 'legacy', file: 'old.json', category: 'web', ipm: 50 };
  state.languages.ru.push({
    word: 'вода', selected: true, rank: 20, sources: [old],
    frequencyProfile: water, frequency_interval: water.frequency_interval,
    frequency_score: water.frequency_score, category_breakdown: water.category_breakdown,
    analysis: { methodology_version: water.methodology_version, frequency: water }
  });
  const restored = roundTrip(state);
  assert.equal(restored.languages.ru[0].frequencyProfile.combined_ipm, 467.426759);
  const edited = updateCandidate(restored, 'ru', 0, 'word', 'ректификация');
  assert.equal(edited.frequencyProfile, null);
  assert.equal(edited.frequency_interval, null);
  assert.equal(edited.rank, null);
  assert.equal(edited.selected, false);
  assert.deepEqual(edited.sources, []);
  assert.equal(candidateFrequencyScore(edited), -Infinity);
  assert.doesNotMatch(renderCandidateEvidenceDetails(edited), /old.json|467\.426759/);

  edited.frequencyProfile = partial;
  const row = roundTrip(restored).languages.ru[0];
  assert.deepEqual(row.frequencyProfile.combined_ipm_interval, partial.combined_ipm_interval);
  assert.equal(row.frequencyProfile.combined_ipm, null);
  const html = renderCandidateEvidenceDetails(row);
  assert.match(html, /≥ 0\.062255/);
  assert.match(html, /rnc-orig[^<]+<span[^>]*>[^<]+IPM —/);
  assert.match(html, /ruwac\.out/);
  assert.equal((html.match(/ · IPM /g) ?? []).length, 3);

  const tiny = { ...old, ipm: 0.000001 };
  assert.match(renderCandidateEvidenceDetails({ sources: [tiny] }), /IPM 0\.000001/);
  edited.sources = [{ id: 'count', file: 'raw', category: 'web', count: 10 }];
  assert.deepEqual(roundTrip(restored).languages.ru[0].sources, []);
} finally {
  globalThis.fetch = originalFetch;
  clearFrequencyCacheForTests();
}
