#!/usr/bin/env node
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const moduleUrl = name => pathToFileURL(resolve('associativvordes/js', name)).href;
const { lexicalModelDescriptor, selectHighestFrequencyPerModel } = await import(moduleUrl('candidate-model-family.js'));
const { buildSearchForm } = await import(moduleUrl('search-normalizer.js'));
const { LANGUAGE_SOURCES } = await import(moduleUrl('config-frequency-sources.js'));
const { getFrequencyProfile } = await import(moduleUrl('frequency-loader.js'));
const deploy = JSON.parse(await readFile('associativvordes/search-index/manifest.json', 'utf8'));
const cases = {
  en: [
    ['regul', 'root', ['regulation', 'regulationism', 'regulations', 'deregulation']],
    ['anim', 'root', ['animation', 'animator', 'animations']],
    ['trans', 'preposition', ['transcribe', 'transport']],
    ['tion', 'affix', ['regulation', 'animation', 'animations']],
  ],
  de: [['regul', 'root', ['regulär', 'Regulierung', 'Regulierungen', 'Deregulierung', 'Reglementierung']]],
  fr: [['regl', 'root', ['règlement', 'réglementation', 'réglementer']], ['regul', 'root', ['régulation', 'régulateur']]],
  es: [['regl', 'root', ['regla', 'reglamento', 'reglamentar', 'reglamentación']]],
  it: [['scriv', 'root', ['scrivere', 'scrittura', 'scritto']]],
  ru: [['регул', 'root', ['регуляция', 'регулятор', 'регуляторы', 'регулирование']]],
};
const language = process.argv[2];
if (!cases[language]) throw new Error('Run with one of en,de,fr,es,it,ru');
const originalConfig = LANGUAGE_SOURCES[language];
const historicalSourceIds = new Set(deploy.languages[language].source_files);
globalThis.fetch = async function fetchCurrentLocalAsset(url) {
  const file = decodeURI(new URL(url, 'https://example.invalid/associativvordes/').pathname);
  return new Response(await readFile(resolve('.' + file)));
};

function short(profile) {
  return {
    score: profile.frequency_score, interval: profile.frequency_interval,
    sources: Object.fromEntries(Object.values(profile.category_breakdown).flatMap(
      category => category.source_ids.map((id,index) => [id, category.ipm_values[index]]),
    )),
  };
}

const results = [];
for (const [root, elementType, forms] of cases[language]) {
  const rows = [];
  for (const word of forms) {
    LANGUAGE_SOURCES[language] = originalConfig;
    const current = short(await getFrequencyProfile(language, word));
    LANGUAGE_SOURCES[language] = Object.fromEntries(Object.entries(originalConfig).map(([category, files]) => [
      category, files.filter(file => historicalSourceIds.has(`${category}/${typeof file === 'string' ? file : file.file}`)),
    ]));
    const oldConfigOnCurrentBytes = short(await getFrequencyProfile(language, word));
    const search_form = buildSearchForm(word);
    const matched = search_form.includes(buildSearchForm(root));
    const candidate = { word, search_form, frequency_score: current.score };
    const model = matched ? lexicalModelDescriptor(candidate, root, language, elementType) : null;
    rows.push({ word, matched, model: model && { key: model.key, first_element: model.analysis.first_meaningful_derivational_element,
                   parser_confidence: model.analysis.analysis_confidence },
                 current, old_config_on_current_bytes: oldConfigOnCurrentBytes });
  }
  const recognized = rows.filter(row => row.matched).map(row => ({ word: row.word, frequency_score: row.current.score, elementType }));
  const grouped = elementType === 'root' ? selectHighestFrequencyPerModel(recognized, root, language, elementType) : null;
  results.push({ root, element_type: elementType, rows, current_provisional_model_representatives: grouped?.candidates.map(row=>row.word) ?? null });
}
LANGUAGE_SOURCES[language] = originalConfig;
console.log(JSON.stringify({language, conditions: 'Current local frequency bytes, with and without the five sources missing from static v4; lexical form lookup only.', results}, null, 2));
