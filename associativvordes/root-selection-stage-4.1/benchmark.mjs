import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { gunzipSync } from 'node:zlib';
import { resolveAssociativeFamily } from '../js/associative-family-registry.js';
import { createRootClassifier } from './classifier.mjs';

const here = path => new URL(path, import.meta.url);
const read = path => readFileSync(here(path));
const json = path => JSON.parse(read(path));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const lock = json('input-lock.json');
for (const [path, digest] of Object.entries(lock.local_files)) {
  if (sha256(read(path)) !== digest) throw new Error(`Unexpected input version: ${path}`);
}

const review = json('controls.json');
const development = gunzipSync(read('../evaluation-stage-3.4/results/development-details.jsonl.gz')).toString();
const families = new Map();
const studied = new Set(review.rows.filter(row => row.family).map(row => `et11:family:${row.family}`));
for (const line of development.trimEnd().split('\n')) {
  // Carry over production route observations and selection IDs. Membership labels are unused.
  const { family_id, language, tier, carrier_found, query_status } = JSON.parse(line);
  if (tier !== 'working_etalon' || !studied.has(family_id)) continue;
  const group = families.get(family_id) ?? {};
  const counts = group[language] ?? { rows: 0, forms_found: 0, rows_with_completed_query: 0 };
  counts.rows++;
  counts.forms_found += Number(carrier_found);
  counts.rows_with_completed_query += Number(query_status === 'completed');
  group[language] = counts;
  families.set(family_id, group);
}

const catalogue = json('catalogue.json');
const hybrid = createRootClassifier(catalogue);
const channels = ['surface_registry', 'dictionary_stem', 'infinitive_ending', 'historical_stem', 'hybrid'];
const details = review.rows.map(({ id, frame, form, kind, family, ...expected }) => {
  const request = { form, kind };
  const entry = kind === 'word' ? catalogue.entries.find(row => row.form.toLowerCase() === form.toLowerCase()) : null;
  const sourceAnalysis = entry?.analysis;
  const legacy = resolveAssociativeFamily(form, { elementType: kind === 'preposition' ? 'preposition' : 'root' });
  const result = hybrid(request);
  const predictions = {
    surface_registry: { normativeForm: legacy?.canonical, route: legacy?.id },
    dictionary_stem: { normativeForm: sourceAnalysis?.stem },
    infinitive_ending: { normativeForm: kind === 'word' && /[aei]r$/i.test(form) ? form.toLowerCase().slice(0, -2) : undefined },
    historical_stem: { normativeForm: sourceAnalysis?.historicalBases?.find(row => row.role === 'supine')?.form },
    hybrid: { normativeForm: result.normativeForm, lexicalType: result.lexicalType, status: result.status,
      familyResearch: result.familyResearch, exceptionId: result.exceptionId ?? result.morphology?.exceptionId },
  };
  if (family && !families.has(`et11:family:${family}`)) throw new Error(`Family is outside development: ${family}`);
  return { id, frame, request, development_family_id: family ? `et11:family:${family}` : null,
    expected, predictions, decision: result };
});

const oracle = spawnSync('python3', ['-B', here('score.py').pathname], {
  input: JSON.stringify({ details, channels }), encoding: 'utf8', maxBuffer: 4 * 1024 * 1024,
});
if (oracle.error || oracle.status !== 0) throw new Error(oracle.stderr || String(oracle.error));
const report = {
  version: 'stage-4.1-benchmark-v1', controls_version: review.version, catalogue_version: catalogue.version,
  production_sha: lock.production_sha, stage_3_sha: lock.stage_3_sha, inputs: lock.local_files,
  scope: 'fixed controls and subset of the public development replay',
  independent_test_used: false, validation_used: false,
  scores: JSON.parse(oracle.stdout),
  baseline_development_routes: Object.fromEntries([...families].sort(([a], [b]) => a.localeCompare(b))),
  details,
};
const stable = JSON.stringify(report, null, 2) + '\n';
const output = here('results.json');
if (process.argv.length !== 3 || !['--check', '--write'].includes(process.argv[2])) {
  throw new Error('Specify --check or --write');
}
if (process.argv[2] === '--check') {
  if (stable !== read('results.json').toString()) throw new Error('Benchmark replay differs from results.json');
} else {
  const temporary = here(`results.${process.pid}.tmp`);
  writeFileSync(temporary, stable, { flag: 'wx' });
  renameSync(temporary, output);
}
console.log(JSON.stringify(report.scores));
