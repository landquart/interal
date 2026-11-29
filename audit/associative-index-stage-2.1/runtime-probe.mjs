#!/usr/bin/env node
import { readFile } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = process.cwd();
const moduleUrl = name => pathToFileURL(resolve(root, 'associativvordes/js', name)).href;
const { FamilyIndexLoader, createFamilyIndexFetch } = await import(moduleUrl('family-index-loader.js'));
const { createCandidateIndexLoader } = await import(moduleUrl('candidate-index-loader.js'));
const { findRootMatch } = await import(moduleUrl('root-matcher.js'));
const { meanNonZero, ipmToScore } = await import(moduleUrl('frequency-loader.js'));
const { calculateAssociationScore, calculateFinalScore } = await import(moduleUrl('association-analyzer.js'));
const { LANGUAGE_SOURCES } = await import(moduleUrl('config-frequency-sources.js'));

function countReads() {
  const reads = [];
  async function fetchFile(url) {
    const pathname = decodeURI(new URL(url, 'https://interal.invalid/associativvordes/').pathname);
    try {
      const bytes = await readFile(resolve(root, pathname.slice(1)));
      reads.push({ pathname, bytes: bytes.length });
      return new Response(bytes);
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      reads.push({ pathname, bytes: 0 });
      return new Response(null, { status: 404 });
    }
  }
  return { reads, fetchFile };
}

function countCases(members) {
  const counts = new Map();
  for (const rows of members) {
    for (const row of rows) counts.set(row.lemma_id, 1 + (counts.get(row.lemma_id) ?? 0));
  }
  return [...counts.values()].filter(count => count > 1).length;
}

async function query(alias, language, elementType = 'root') {
  const { reads, fetchFile } = countReads();
  const family = new FamilyIndexLoader({ fetchJson: createFamilyIndexFetch(fetchFile) });
  const calc = createCandidateIndexLoader({ fetch: fetchFile, preferStatic: true, familyIndexLoader: family });
  const startCold = performance.now();
  const first = await calc.loadCandidateEntries(language, alias, { elementType });
  const coldMs = performance.now() - startCold;
  const readCount = reads.length;
  const coldBytes = reads.reduce((sum, item) => sum + item.bytes, 0);
  const startWarm = performance.now();
  const warm = await calc.loadCandidateEntries(language, alias, { elementType });
  const warmMs = performance.now() - startWarm;
  const warmReads = reads.length - readCount;
  const familyCacheEntries = family.cache.size;
  const indexDiagnostics = calc.getCandidateIndexDiagnostics();
  const ids = elementType === 'root' ? await family.resolveAlias(alias) : [];
  const fromMultipleFamilies = ids.length > 1 && ids.length <= 25
    ? countCases(await Promise.all(ids.map(id => family.members(id, language))))
    : null;
  if (warm.length !== first.length) throw new Error(`Unstable result count for ${alias}/${language}`);
  return {
    alias, language, element_type: elementType, cold_ms: +coldMs.toFixed(3), warm_ms: +warmMs.toFixed(3),
    cold_reads: readCount, cold_bytes: coldBytes, warm_reads: warmReads,
    family_cache_entries: familyCacheEntries,
    static_candidate_ids: indexDiagnostics.candidateIds,
    suppression_reason: indexDiagnostics.querySuppressedReason ?? null, count: first.length, family_ids: ids,
    multi_family_lemma_ids_in_raw_buckets: fromMultipleFamilies,
    tracked_fac_examples: alias === 'fac' ? ['rektifizieren', 'purifizieren'].map(word => ({
      word, retrieved: first.some(row => row.word.toLowerCase() === word),
    })) : undefined,
    returned_family_ids: [...new Set(first.map(row => row.family_id).filter(Boolean))],
    paths: reads.slice(0, readCount).map(item => item.pathname),
  };
}

const cases = [];
for (const [alias, language, type] of [
  ['regul', 'en'], ['regul', 'de'], ['regul', 'fr'], ['regul', 'es'],
  ['regul', 'it'], ['regul', 'ru'], ['ocul', 'en'], ['inter', 'es'],
  ['alter', 'de'], ['script', 'it'], ['val', 'fr'], ['nat', 'fr'],
  ['inter', 'es', 'preposition'], ['ocul', 'fr', 'preposition'], ['fac', 'de'],
]) {
  cases.push(await query(alias, language, type));
}

const manifestPath = 'associativvordes/search-index/manifest.json';
const searchManifest = JSON.parse(await readFile(manifestPath, 'utf8'));
const corpusGaps = {};
for (const [lang, categories] of Object.entries(LANGUAGE_SOURCES)) {
  const deployed = new Set(searchManifest.languages[lang].source_files);
  corpusGaps[lang] = Object.entries(categories).flatMap(([category, files]) => files.map(
    file => `${category}/${typeof file === 'string' ? file : file.file}`,
  )).filter(id => !deployed.has(id));
}

const a = calculateAssociationScore({ directness: 75, field_relatedness: 100, domain_shift: 25 });
const example = findRootMatch('reglement', 'regul', 'fr');
console.log(JSON.stringify({
  cases,
  process_peak_rss_kib: process.resourceUsage().maxRSS,
  corpus_gaps: corpusGaps,
  separate_numeric_probe: {
    a_runtime: a, p_runtime: calculateFinalScore({ frequency_score: 60, association_score: a }),
    a_methodology: 75, p_methodology: 45,
    ipm: [0, 10], current_nominal_ipm: meanNonZero([0, 10]), full_source_mean_ipm: 5,
    current_nominal_f: ipmToScore(meanNonZero([0, 10])), full_source_mean_f: ipmToScore(5),
  },
  exact_runtime_match_reglement_regul: example ?? null,
}, null, 2));
