// Replay deployed modules and pinned repository bytes without network access.
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';

const root = resolve(process.argv[2]);
const workload = JSON.parse(await readFile(process.argv[3], 'utf8'));
const loadModule = (name) => import(pathToFileURL(resolve(root, 'associativvordes/js', name)));
const { createCandidateIndexLoader } = await loadModule('candidate-index-loader.js');
const { getFrequencyProfile } = await loadModule('frequency-loader.js');
const { calculateAssociationScore, calculateFinalScore } = await loadModule('association-analyzer.js');
const sha = new Map();
let requests = 0;
let bytes = 0;
async function localFetch(url) {
  const address = new URL(String(url), 'https://local.invalid/associativvordes/');
  const file = resolve(root, '.' + decodeURIComponent(address.pathname));
  if (!file.startsWith(root + sep) || address.hostname !== 'local.invalid') throw new Error('external request');
  try {
    const data = await readFile(file);
    requests++;
    bytes += data.length;
    if (!sha.has(address.pathname)) sha.set(address.pathname, createHash('sha256').update(data).digest('hex'));
    return new Response(data);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return new Response(null, { status: 404 });
  }
}
globalThis.fetch = localFetch;
const output = [];
const timing = [];
for (const { id, language, element, element_kind, observe } of workload.queries) {
  const elementType = element_kind === 'preposition' ? 'preposition' : 'root';
  const loader = createCandidateIndexLoader({ fetch: localFetch, searchBaseUrl: './search-index/' });
  const wanted = new Set(observe.map(word => word.normalize('NFC').toLowerCase()));
  const started = performance.now();
  try {
    const entries = await loader.loadCandidateEntries(language, element, { elementType });
    const diagnostic = loader.getCandidateIndexDiagnostics();
    const retained = entries.filter(entry => wanted.has(String(entry.word).normalize('NFC').toLowerCase()));
    output.push({
      id, status: 'completed', elementType, count: entries.length, outsideObservation: entries.length - retained.length,
      candidates: retained.map((entry) => ({
        word: entry.word, lemma_id: entry.lemma_id ?? null,
        family_id: entry.family_id ?? null, indexed: entry.family_indexed === true,
        verified_family: entry.family_verified === true,
      })),
      diagnostics: {
        validationErrors: diagnostic.validationErrors,
        tooWide: diagnostic.tooWide ?? diagnostic.searchTooBroad ?? null,
        status: diagnostic.familyIndexStatus ?? null,
      },
    });
  } catch (error) {
    output.push({ id, status: 'technical_failure', code: error.code ?? 'error', candidates: [] });
  }
  timing.push(performance.now() - started);
}
const profiles = [];
for (const { id, language, word } of workload.frequency) {
  profiles.push({ id, profile: await getFrequencyProfile(language, word) });
}
const arithmetic = workload.arithmetic.map(({ id, directness, field_relatedness, domain_shift, frequency_score }) => {
  const a = calculateAssociationScore({ directness, field_relatedness, domain_shift });
  return { id, A: a, P: calculateFinalScore({ frequency_score, association_score: a }) };
});
console.log(JSON.stringify({
  data: { queries: output, profiles, arithmetic, asset_shas: Object.fromEntries([...sha].sort()) },
  performance: { runtime: process.version, platform: process.platform, arch: process.arch,
    max_rss_kib: process.resourceUsage().maxRSS, requests, bytes, query_ms: timing },
}));
