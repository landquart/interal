import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { LANGUAGE_SOURCES } from '../associativvordes/js/config-frequency-sources.js';
import { clearFrequencyCacheForTests, getFrequencyProfile, getLanguageCategoryWeights, ipmToScore } from '../associativvordes/js/frequency-loader.js';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';

function jsonResponse(data, status = 200) {
  return { ok: status >= 200 && status < 300, status, json: async () => data };
}

function makeFetch(routes) {
  const calls = [];
  const fetch = async url => {
    calls.push(String(url));
    return routes[String(url)] ?? jsonResponse({}, 404);
  };
  fetch.calls = calls;
  return fetch;
}

assert.deepEqual(normalizeLanguageSource('subtitles', 'plain.json'), {
  fileName: 'plain.json',
  sourceId: 'subtitles/plain.json',
  category: 'subtitles',
  optional: false
}, 'string source descriptors normalize to a required bare filename');
assert.deepEqual(normalizeLanguageSource('subtitles', { file: 'object.json', optional: true }), {
  fileName: 'object.json',
  sourceId: 'subtitles/object.json',
  category: 'subtitles',
  optional: true
}, 'object source descriptors normalize to an optional bare filename');
assert.throws(() => normalizeLanguageSource('web', 'https://example.test/file.json'), /must not be a URL/);
assert.throws(() => normalizeLanguageSource('web', '../file.json'), /parent traversal|directory separators/);
assert.throws(() => normalizeLanguageSource('web', 'dir/file.json'), /directory separators/);

const originalFetch = globalThis.fetch;
try {
  LANGUAGE_SOURCES.zz = {
    subtitles: [
      'string-source.json',
      { file: 'object-source.json', optional: true }
    ],
    normative: [
      'required-missing.json',
      { file: 'optional-missing.json', optional: true }
    ],
    web: [],
    mixed: []
  };

  const fetch = makeFetch({
    './frequency lists/zz/string-source.json': jsonResponse({ word: 12 }),
    './frequency lists/zz/object-source.json': jsonResponse({ word: 6 }),
    './frequency lists/zz/required-missing.json': jsonResponse({}, 404),
    './frequency lists/zz/optional-missing.json': jsonResponse({}, 404)
  });
  globalThis.fetch = fetch;
  const profile = await getFrequencyProfile('zz', 'word');

  assert.ok(fetch.calls.includes('./frequency lists/zz/string-source.json'), 'string source forms the correct URL');
  assert.ok(fetch.calls.includes('./frequency lists/zz/object-source.json'), 'object source forms the correct URL from file');
  assert.equal(fetch.calls.some(url => url.includes('[object%20Object]') || url.includes('[object Object]')), false, 'no URL contains [object Object]');
  assert.deepEqual(profile.category_breakdown.subtitles.ipm_values, [12, 6], 'subtitles keeps one IPM value per source descriptor');
  assert.deepEqual(profile.category_breakdown.normative.ipm_values, [null, null], 'missing sources remain unknown, not zero');
  assert.ok(profile.warnings.some(warning => warning.includes('Required frequency file unavailable: zz/normative/required-missing.json (HTTP 404)')), 'required source diagnostics identify required files');
  assert.ok(profile.warnings.some(warning => warning.includes('Optional frequency file unavailable: zz/normative/optional-missing.json (HTTP 404)')), 'optional source diagnostics identify optional files');

  const enFetch = makeFetch({
    './frequency lists/en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json': jsonResponse({ manualenglishcandidate: 8 }),
    './frequency lists/en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json': jsonResponse({ manualenglishcandidate: 6 }),
    './frequency lists/en/bnc-clean2.lemmatized_spacy_ipm6.json': jsonResponse({ manualenglishcandidate: 4 }),
    './frequency lists/en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json': jsonResponse({ manualenglishcandidate: 2 }),
    './frequency lists/en/english_mixed.lemma.cleaned_ipm6.json': jsonResponse({ manualenglishcandidate: 5 })
  });
  globalThis.fetch = enFetch;
  const enProfile = await getFrequencyProfile('en', 'manualenglishcandidate');
  assert.deepEqual(enFetch.calls, [
    './frequency lists/en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json',
    './frequency lists/en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json',
    './frequency lists/en/bnc-clean2.lemmatized_spacy_ipm6.json',
    './frequency lists/en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json',
    './frequency lists/en/english_mixed.lemma.cleaned_ipm6.json'
  ], 'manual English candidate fetches all five English frequency files');
  assert.deepEqual(enProfile.category_breakdown.subtitles.ipm_values, [8, 6], 'English subtitles category contains two source values');
  assert.equal(enFetch.calls.some(url => url.includes('[object%20Object]') || url.includes('[object Object]')), false, 'English source URLs never contain [object Object]');
} finally {
  delete LANGUAGE_SOURCES.zz;
  globalThis.fetch = originalFetch;
}

console.log('frequency-loader source descriptor tests passed');

// The seven projections are required observations, not dictionaries proving a zero for every missing lemma.
const samples = [
  ['en','mixed','english_mixed.lemma.cleaned_ipm6.json','music',207.368553],
  ['de','mixed','german_mixed.rank_ipm6.json','Musik',104.139036],
  ['fr','mixed','french_mixed.lemma.cleaned_ipm6.json','chanson',54.437901],
  ['es','web','fineweb2_es.lemma.cleaned_ipm6.json','música',179.196137],
  ['it','normative','italian_news.lemma.cleaned_ipm6.json','musica',257.857166],
  ['it','mixed','it_mixed_50m.lemma.cleaned_final_ipm6.json','musica',168.699202],
  ['ru','mixed','russian_mixed.rank_ipm6.json','музыка',153.753053]
];
try {
  clearFrequencyCacheForTests();
  const calls = [];
  globalThis.fetch = async url => {
    const relative = String(url).split('/').slice(-2).join('/');
    calls.push(relative);
    return jsonResponse(JSON.parse(await readFile(new URL('./fixtures/associative-frequency/'+relative,import.meta.url),'utf8')));
  };
  for (const [lang,category,file,word,ipm] of samples) {
    const weight = category === 'mixed' ? .10 : .30;
    const profile = await getFrequencyProfile(lang,word);
    const c = profile.category_breakdown[category];
    assert.ok(Math.abs(getLanguageCategoryWeights(lang)[category] - weight) < 1e-12);
    const i = c.source_ids.indexOf(category+'/'+file);
    assert.notEqual(i,-1);
    assert.equal(c.ipm_values[i],ipm);
    assert.equal(c.category_score,ipmToScore(ipm));
    assert.ok(calls.includes(lang+'/'+file));
    const unknown = await getFrequencyProfile(lang,'notanobservedcontrolword');
    assert.ok(unknown.warnings.includes('Word not observed in incomplete frequency list: '+lang+'/'+category+'/'+file));
    const absent = unknown.category_breakdown[category];
    assert.equal(absent.ipm_values[i],null);
    assert.deepEqual(absent.ipm_intervals[i],{min:0,max:null});
  }
  // Existing NFC/lowercase policy: the last ranked spelling wins in the lookup Map.
  for (const word of ['Morgen','morgen']) assert.equal((await getFrequencyProfile('de',word)).category_breakdown.mixed.ipm_values[0],61.179246);
  clearFrequencyCacheForTests();
  globalThis.fetch = async url => String(url).includes('russian_mixed.') ? jsonResponse(null,404) : jsonResponse({музыка:5});
  const missing=await getFrequencyProfile('ru','музыка');
  assert.equal(missing.frequency_score,null);
  assert.ok(missing.warnings.some(x=>x.includes('Required frequency file unavailable: ru/mixed/')));
} finally {
  globalThis.fetch=originalFetch;
  clearFrequencyCacheForTests();
}
