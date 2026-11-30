import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { createRootClassifier } from './classifier.mjs';
import { compareFullForms, INTERNATIONAL_LANGUAGES, screenCommonIE, screenInternationalism } from './screens.mjs';

const read = name => JSON.parse(readFileSync(new URL(name, import.meta.url)));
const catalogue = read('catalogue.json');
const classify = createRootClassifier(catalogue);
const word = form => classify({ kind: 'word', form });

test('published owner, development and methodology controls', () => {
  for (const { id, kind, form, family, frame, ...expected } of read('controls.json').rows) {
    const result = classify({ kind, form });
    for (const [field, value] of Object.entries(expected)) {
      assert.equal(result[field] ?? (field === 'exceptionId' ? result.morphology?.exceptionId : undefined), value, id);
    }
  }
});

test('a known historical base is transferred for review without acquiring normative identity', () => {
  const result = word('scriber');
  assert.deepEqual(result.historicalRoute.map(({ form, status }) => [form, status]),
    [['script', 'requires_correspondence_review']]);
  assert.equal(classify({ kind: 'normative_root', form: 'script' }).rootId, null);
  assert.equal(word('Poner').historicalRoute[0].form, 'pon');
  assert.equal(word('Poner').historicalRoute[0].role, 'present');
});

test('standalone attestation is mandatory and target word selects the grammatical rules', () => {
  assert.equal(word('scrib').reason, 'source_word_unestablished');
  assert.equal(word('notscriber').reason, 'source_word_unestablished');
  assert.equal(word('-ceder').reason, 'bound_morphology');
  assert.equal(classify({ kind: 'preposition', form: 'inter' }).status, 'not_applicable');
  assert.equal(classify({ kind: 'affix', form: 'er' }).normativeForm, null);
  assert.equal(classify({ kind: 'normative_root', form: 'regul' }).rootId, word('regular').rootId);
  assert.equal(classify({ kind: 'normative_root', form: 'poner' }).normativeForm, null);
  assert.equal(classify({ kind: 'normative_root', form: 'posit-' }).normativeForm, 'posit');
  assert.equal(classify({ kind: 'normative_root', form: 'struct-', senseId: 'foreign' }).normativeForm, null);
});

test('identical spelling and the same Latin etymon preserve independent sense and root IDs', () => {
  const copy = structuredClone(catalogue);
  const original = copy.entries.find(entry => entry.form === 'scriber');
  const second = { ...original };
  for (const field of ['sourceId', 'rootId', 'lexemeId', 'senseId', 'branchId']) second[field] += ':fixture';
  second.gloss = 'Другой смысл, тестовая фикстура';
  copy.entries.push(second);
  const classifyBoth = createRootClassifier(copy);
  assert.equal(classifyBoth({ kind: 'word', form: 'scriber' }).reason, 'ambiguous_source_word');
  assert.equal(classifyBoth({ kind: 'normative_root', form: 'scrib' }).reason, 'ambiguous_source_word');
  for (const entry of [original, second]) {
    const result = classifyBoth({ kind: 'word', form: 'scriber', senseId: entry.senseId });
    assert.equal(result.sourceWord.gloss, entry.gloss);
    assert.equal(result.rootId, entry.rootId);
  }
  second.rootId = original.rootId;
  assert.throws(() => createRootClassifier(copy), /Conflicting scope/);
});

test('internationalism compares full forms using both bounds and verified sense and part of speech', () => {
  assert.equal(compareFullForms('ir', 'ire').passes, false);
  assert.equal(compareFullForms('aire', 'aire').passes, true);
  assert.equal(compareFullForms('migrar', 'migrate').passes, false);
  assert.equal(compareFullForms('achtung', 'áchttung').passes, true);
  assert.deepEqual(compareFullForms('abcdefgh', 'abcxefgy'), {
    left: 'abcdefgh', right: 'abcxefgy', distance: 2, passes: true,
  });
  assert.equal(compareFullForms('abcde', 'abxdy').passes, false);
  const verb = { form: 'adaptar', partOfSpeech: 'verb', equivalent: true };
  const reviewed = Object.fromEntries(INTERNATIONAL_LANGUAGES.slice(0, 5)
    .map(language => [language, { complete: true, alternatives: [verb] }]));
  assert.equal(screenInternationalism('adaptar', 'verb', reviewed).outcome, 'pass');
  reviewed.en.alternatives = [{ ...verb, partOfSpeech: 'noun' }];
  assert.equal(screenInternationalism('adaptar', 'verb', reviewed).outcome, 'unknown');
  reviewed.de.alternatives = [{ ...verb, equivalent: false }];
  assert.equal(screenInternationalism('adaptar', 'verb', reviewed).outcome, 'fail');
  assert.equal(screenInternationalism('adaptar', 'verb').outcome, 'unknown');
  assert.equal(compareFullForms('radio', 'радио').passes, true);
});

const allIE = ['en', 'de', 'fr', 'es', 'it', 'ru', 'el', 'hi', 'fa'];
const flags = Object.fromEntries(['semantics', 'wordFormation', 'conflicts']
  .map(name => [name, { outcome: 'pass', evidence: ['directive'] }]));
const reviewedIE = (similarity, languagesWithCognate) => ({ ...flags, languages: Object.fromEntries(allIE.map(language =>
  [language, { graphic: similarity, phonetic: similarity, cognate: languagesWithCognate.includes(language), evidence: ['directive'] }])) });

test('common IE uses nine weighted languages, a two-group proof and exact bounds', () => {
  const onThreshold = screenCommonIE(reviewedIE(0.4, ['en', 'fr']));
  assert.equal(onThreshold.pi, 40);
  assert.equal(onThreshold.outcome, 'pass');
  assert.equal(screenCommonIE(reviewedIE(0.39, ['en', 'fr'])).outcome, 'fail');
  assert.equal(screenCommonIE(reviewedIE(0.8, ['en', 'de'])).outcome, 'fail');
  const partial = reviewedIE(0.8, ['en', 'fr']);
  delete partial.languages.de;
  assert.equal(screenCommonIE(partial).outcome, 'unknown');
  assert.equal(screenCommonIE(partial).pi, null);
  const weighted = reviewedIE(0.5, ['en', 'fr']);
  weighted.languages.en.graphic = 0.8;
  weighted.languages.en.phonetic = 0.6;
  const expected = 50 + 20 * 1493000 / 3503500;
  assert.ok(Math.abs(screenCommonIE(weighted).pi - expected) < 1e-12);
});

test('the engine gates all three outcomes in order and surfaces rule/proof disagreements', () => {
  const copy = structuredClone(catalogue);
  const entry = copy.entries.find(row => row.form === 'audir');
  const exact = { form: 'audir', equivalent: true, partOfSpeech: 'verb', evidence: ['directive'] };
  entry.internationalism = Object.fromEntries(INTERNATIONAL_LANGUAGES.slice(0, 5)
    .map(language => [language, { complete: false, alternatives: [exact] }]));
  entry.commonIE = reviewedIE(0.8, ['en', 'fr']);
  const classifyAudir = () => createRootClassifier(copy)({ kind: 'word', form: 'audir' });
  assert.equal(classifyAudir().lexicalType, 'internationalism');
  assert.equal(classifyAudir().screens.commonIE.outcome, 'not_evaluated');
  const fails = { complete: true, alternatives: [], evidence: ['directive'] };
  entry.internationalism = { en: fails, de: fails };
  assert.equal(classifyAudir().lexicalType, 'common_indo_european');
  assert.equal(classifyAudir().status, 'excluded');
  entry.commonIE = reviewedIE(0.8, ['en', 'de']);
  assert.equal(classifyAudir().lexicalType, 'potential_associative');
  assert.equal(classifyAudir().status, 'eligible');
  delete entry.commonIE;
  assert.equal(classifyAudir().status, 'undetermined');
  copy.entries.find(row => row.form === 'migrar').internationalism = { en: fails, de: fails };
  const migrar = createRootClassifier(copy)({ kind: 'word', form: 'migrar' });
  assert.equal(migrar.status, 'excluded');
  assert.equal(migrar.conflict, true);
});

test('accepts verified nonverbal stems and fails closed on unverified or inconsistent input', () => {
  assert.equal(word('ocule').normativeForm, 'ocul');
  const copy = structuredClone(catalogue);
  const entry = copy.entries.find(row => row.form === 'audir');
  entry.analysis.stemRole = 'supine';
  const withoutPresent = createRootClassifier(copy)({ kind: 'word', form: 'audir' });
  assert.equal(withoutPresent.normativeForm, null);
  assert.equal(withoutPresent.reason, 'latin_present_stem_missing');
  entry.analysis.stem = 'audit';
  assert.throws(() => createRootClassifier(copy), /Inconsistent infinitive/);
  assert.throws(() => classify({ kind: 'candidate', form: 'audir' }), /typed/);
  assert.throws(() => classify({ kind: 'word', form: 'audir', senseId: 0 }), /selector/);
  assert.equal(classify({ kind: 'word', form: 'unlisted', lexicalType: 'internationalism' }).status, 'undetermined');
  assert.throws(() => { word('audir').evidence[0].title = 'changed'; }, TypeError);
});
