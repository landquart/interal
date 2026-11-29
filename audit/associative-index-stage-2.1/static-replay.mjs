#!/usr/bin/env node
// Run the upstream validator with memoized pure boundary and gram calculations.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const validator = resolve('scripts/validate-associative-static-search-index.mjs');
const postings = resolve('associativvordes/js/affix-boundary-index.js');
const dataUrl = content => 'data:text/javascript;base64,' + Buffer.from(content).toString('base64');

function replaceOnce(source, expected, replacement) {
  assert.equal(source.split(expected).length, 2, 'The upstream validator changed. Review this diagnostic first.');
  return source.replace(expected, replacement);
}

function absoluteImports(source, origin, alternatives = new Map()) {
  return source.replace(/from '(\.\.?\/[^']+)'/g, (_, path) => {
    const absolute = resolve(dirname(origin), path);
    return `from '${alternatives.get(absolute) ?? pathToFileURL(absolute).href}'`;
  });
}

const upstreamPostings = await readFile(postings, 'utf8');
const postingsWithCache = 'const normalizedGrams = new Map();\n' + replaceOnce(
  upstreamPostings, 'const normalizedGram = buildSearchForm(gram);',
  `let normalizedGram = normalizedGrams.get(gram);
  if (normalizedGram === undefined) {
    normalizedGram = buildSearchForm(gram);
    normalizedGrams.set(gram, normalizedGram);
  }`,
);
const overrides = new Map([[postings, dataUrl(absoluteImports(postingsWithCache, postings))]]);
const upstreamValidator = await readFile(validator, 'utf8');
const validationWithCache = replaceOnce(
  upstreamValidator, 'function createBoundaryCache(searchForms, language, maxEntries = 50000)',
  'function createBoundaryCache(searchForms, language, maxEntries = searchForms.length)',
);
const { validateStaticSearchIndex } = await import(dataUrl(
  absoluteImports(validationWithCache, validator, overrides),
));

const languages = process.argv.length > 2 ? process.argv.slice(2) : ['en', 'de', 'fr', 'es', 'it', 'ru'];
const started = performance.now();
const results = {};
for (const language of languages) {
  assert.ok(['en', 'de', 'fr', 'es', 'it', 'ru'].includes(language));
  const languageStart = performance.now();
  const report = await validateStaticSearchIndex({
    indexRoot: 'associativvordes/search-index', languages: [language], strict: true,
  });
  results[language] = { ...report, elapsed_s: (performance.now() - languageStart) / 1000 };
  console.error(`${language}: ${report.valid ? 'PASS' : 'FAIL'}`);
}
const valid = Object.values(results).every(result => result.valid);
console.log(JSON.stringify({
  valid, results, elapsed_s: (performance.now() - started) / 1000,
  peak_rss_kib: process.resourceUsage().maxRSS,
}, null, 2));
if (!valid) process.exitCode = 1;
