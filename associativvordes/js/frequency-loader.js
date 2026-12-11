import { withRequestDeadline } from '../../shared/request-deadline.mjs';
import { METHODOLOGY_VERSION } from '../../shared/methodology-calculation.mjs';
import { BASE_CATEGORY_WEIGHTS, CATEGORY_ORDER, FREQUENCY_LIST_BASE_PATH, LANGUAGE_SOURCES } from './config-frequency-sources.js';
import { normalizeLanguageSource } from './language-source-descriptor.js';
import { isAbortError, normalizeAbortError } from './qwen-client.js';

import { aggregateIpmFromBreakdown } from './ipm-aggregate.js';

// Cache only fully loaded maps so cancellation of one run cannot poison another run.
const frequencyCache = new Map();
export const SCORE_CONFIG = { ipmRef: 300 };

// Source-lock 4.7 records unknown or truncated coverage for all 23 adapted tables.
// D344–D346 further establish filtering for the four residual sources.
const INCOMPLETE_SOURCE_FILES = new Set([
  "bnc-clean2.lemmatized_spacy_ipm6.json",
  "corpes_xxi.lemma.cleaned_ipm6.json",
  "deu_lemma_rank_word_ipm_corrected.json",
  "dlexdb.lemma.cleaned_ipm6.json",
  "es_wordlist.lemmatized_stanza_ipm6.json",
  "hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2016_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2016_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_fr_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json",
  "hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json",
  "lexik.wikipedia.lemma.cleaned_ipm6.json",
  "lexique383.livres.lemma.cleaned_ipm6.json",
  "lifcach_1.1_all.lemma.cleaned_ipm6.json",
  "rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json",
  "ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json",
  "sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
  "sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
  "sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
  "sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
]);

export function isIncompleteFrequencySource(source, fileName) {
  return INCOMPLETE_SOURCE_FILES.has(fileName)
    || (typeof source === 'object' && source?.complete === false)
    || /min\d+|top\d+/i.test(fileName);
}

export function meanNonZero(values) {
  if (values.some(v => v == null || !Number.isFinite(v) || v < 0)) return null;
  const valid = values.filter(v => typeof v === 'number' && v >= 0);
  if (!valid.length) return 0;
  return valid.reduce((a, b) => a + b, 0) / valid.length;
}

export function ipmToScore(ipm) {
  if (typeof ipm !== 'number' && !(typeof ipm === 'string' && ipm.trim())) return null;
  const value = Number(ipm);
  if (!Number.isFinite(value) || value < 0) return null;
  // Keep the stored index's log10 rounding for IPM6. Below its resolution
  // log1p avoids losing the observation when adding it to 1.
  if (value < 1e-8) return Math.log1p(value) * (100 / Math.log1p(SCORE_CONFIG.ipmRef));
  return Math.min(100, (Math.log10(1 + value) / Math.log10(1 + SCORE_CONFIG.ipmRef)) * 100);
}

export function normalizeWord(value) {
  return String(value || '').trim().toLowerCase().normalize('NFC');
}

function sourceUrl(language, fileName, basePath = FREQUENCY_LIST_BASE_PATH) {
  return `${basePath}/${encodeURIComponent(language)}/${encodeURIComponent(fileName)}`;
}

function throwIfAborted(signal, stage) {
  if (signal?.aborted) throw normalizeAbortError(signal.reason, { stage });
}

function addIpm(map, word, value) {
  const key = normalizeWord(word);
  if (value == null || (typeof value !== 'number' && typeof value !== 'string')
      || (typeof value === 'string' && value.trim() === '')) return;
  const number = Number(value);
  if (key && Number.isFinite(number) && number >= 0) map.set(key, number);
}

// A ranked row such as {"2364":{"frequency":42.224147}} contains a
// literal lemma. Only explicit records use "frequency" as a field name.
export function isRankedLemmaMap(key, row) {
  return /^\d+$/.test(key) && Object.values(row).every(value => typeof value === 'number');
}

export function normalizeFrequencyData(data) {
  const map = new Map();
  if (!data || typeof data !== 'object') return map;
  if (Array.isArray(data)) {
    for (const record of data) {
      if (!record || typeof record !== 'object') continue;
      addIpm(map, record.word ?? record.lemma ?? record.form, record.ipm ?? record.IPM ?? record.frequency ?? record.freq);
    }
    return map;
  }
  for (const [key, record] of Object.entries(data)) {
    if (typeof record === 'number') { addIpm(map, key, record); continue; }
    if (!record || typeof record !== 'object') continue;
    const explicitWord = record.word ?? record.lemma ?? record.form;
    const explicitValue = record.ipm ?? record.IPM ?? record.frequency ?? record.freq;
    if (explicitValue != null && !isRankedLemmaMap(key, record)) { addIpm(map, explicitWord || key, explicitValue); continue; }
    for (const [nestedWord, nestedValue] of Object.entries(record)) {
      if (typeof nestedValue === 'number') addIpm(map, nestedWord, nestedValue);
      else if (nestedValue && typeof nestedValue === 'object') addIpm(map, nestedWord, nestedValue.ipm ?? nestedValue.IPM ?? nestedValue.frequency ?? nestedValue.freq);
    }
  }
  return map;
}

async function loadFrequencyFile(language, fileName, { signal, basePath = FREQUENCY_LIST_BASE_PATH } = {}) {
  const key = `${basePath}/${language}/${fileName}`;
  throwIfAborted(signal, 'frequency_fetch');
  if (frequencyCache.has(key)) return frequencyCache.get(key);
  let payload;
  try {
    payload = await withRequestDeadline(async requestSignal => {
      const response = await fetch(sourceUrl(language, fileName, basePath), { cache: 'force-cache', signal: requestSignal });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    }, { signal });
  } catch (error) {
    if (isAbortError(error, signal)) throw normalizeAbortError(error, { stage: 'frequency_fetch' });
    throw error;
  }
  throwIfAborted(signal, 'frequency_parse');
  const normalized = normalizeFrequencyData(payload);
  if (normalized.size === 0) throw new Error('Empty or unrecognized frequency table');
  frequencyCache.set(key, normalized);
  return normalized;
}

function extractIpm(data, word) {
  if (!data) return null;
  const key = normalizeWord(word);
  // Search forms can collide (всё/все, найм/наим). Match the index's NFC lemma key.
  if (data instanceof Map) return data.get(key) ?? null;
  return normalizeFrequencyData(data).get(key) ?? null;
}

export function getLanguageCategoryWeights(language) {
  const sources = LANGUAGE_SOURCES[normalizeWord(language)] || {};
  const available = CATEGORY_ORDER.filter(category => Array.isArray(sources[category]) && sources[category].length > 0);
  const totalBase = available.reduce((sum, category) => sum + (BASE_CATEGORY_WEIGHTS[category] || 0), 0);
  if (!totalBase) return {};
  return Object.fromEntries(available.map(category => [category, (BASE_CATEGORY_WEIGHTS[category] || 0) / totalBase]));
}

export async function getFrequencyProfile(language, word, { signal, basePath = FREQUENCY_LIST_BASE_PATH } = {}) {
  const lang = normalizeWord(language);
  const sources = LANGUAGE_SOURCES[lang] || {};
  const categoryWeights = getLanguageCategoryWeights(lang);
  const category_breakdown = {};
  const warnings = [];
  let frequency_score = 0;
  for (const category of CATEGORY_ORDER) {
    throwIfAborted(signal, `frequency:${category}`);
    const files = Array.isArray(sources[category]) ? sources[category] : [];
    if (!files.length) { warnings.push(`No ${category} source for ${lang}`); continue; }
    const ipm_values = [];
    const ipm_intervals = [];
    const source_ids = [];
    for (const source of files) {
      throwIfAborted(signal, `frequency:${category}`);
      let descriptor;
      try {
        descriptor = normalizeLanguageSource(category, source);
        source_ids.push(descriptor.sourceId);
      } catch (error) {
        warnings.push(`Invalid frequency source descriptor for ${lang}/${category}: ${error.message}`);
        source_ids.push(null);
        ipm_values.push(null);
        ipm_intervals.push({ min: 0, max: null });
        continue;
      }
      const { fileName, sourceId, optional } = descriptor;
      try {
        const data = await loadFrequencyFile(lang, fileName, { signal, basePath });
        throwIfAborted(signal, `frequency:${category}`);
        const observed=extractIpm(data, word);
        const truncated = isIncompleteFrequencySource(source, fileName);
        const cutoff=typeof source==='object' && source.cutoffIpm != null ? Number(source.cutoffIpm) : NaN;
        if (observed === null && truncated) {
          ipm_values.push(null);
          ipm_intervals.push({ min: 0, max: Number.isFinite(cutoff) && cutoff >= 0 ? cutoff : null });
          warnings.push(`Frequency is unobserved in an incomplete source: ${lang}/${sourceId}`);
        } else {
          const ipm = observed ?? 0;
          ipm_values.push(ipm);
          ipm_intervals.push({ min: ipm, max: ipm });
        }
      } catch (error) {
        if (isAbortError(error, signal)) throw normalizeAbortError(error, { stage: `frequency:${category}` });
        const requiredness = optional ? 'Optional' : 'Required';
        warnings.push(`${requiredness} frequency file unavailable: ${lang}/${sourceId} (${error.message})`);
        ipm_values.push(null);
        ipm_intervals.push({ min: 0, max: null });
      }
    }
    const category_ipm = meanNonZero(ipm_values);
    if (category_ipm === 0) warnings.push(`Word not found in ${category} corpus for ${lang}`);
    const category_score = ipmToScore(category_ipm);
    const category_weight = categoryWeights[category] || 0;
    frequency_score = frequency_score == null || category_score == null ? null : frequency_score + category_weight * category_score;
    const category_interval = {
      min: ipmToScore(ipm_intervals.reduce((sum, value) => sum + value.min, 0) / files.length),
      max: ipm_intervals.some(value => value.max == null) ? 100 : ipmToScore(ipm_intervals.reduce((sum, value) => sum + value.max, 0) / files.length)
    };
    category_breakdown[category] = { source_ids, ipm_intervals, category_interval, available: category_ipm != null, files_count: files.length, ipm_values, category_ipm, category_score, category_weight };
  }
  const categories = Object.values(category_breakdown);
  if (!categories.length) frequency_score = null;
  if (frequency_score != null) frequency_score = Math.min(100, frequency_score);
  const weightedBound = bound => Math.min(100, categories.reduce(
    (sum, category) => sum + category.category_weight * category.category_interval[bound], 0
  ));
  const frequency_interval = { min: weightedBound('min'), max: categories.length ? weightedBound('max') : 100 };
  return { methodology_version: METHODOLOGY_VERSION, frequency_interval, frequency_score, ...aggregateIpmFromBreakdown(category_breakdown), category_breakdown, warnings };
}

export function clearFrequencyCacheForTests() {
  frequencyCache.clear();
}
