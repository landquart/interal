// Opt-in only. This consumer does not switch the deployed source list or mix editions.
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadIndex } from './load-index.mjs';
import { BASE_CATEGORY_WEIGHTS } from '../../../js/config-frequency-sources.js';
import { ipmToScore } from '../../../js/frequency-loader.js';
import { aggregateIpmFromBreakdown, categoryIpmInterval } from '../../../js/ipm-aggregate.js';
import { validIndexFrequency } from '../../../js/index-frequency-profile.js';

function check(value, error) {
  if (!value) throw new Error(error);
}
const close = (x, y) => x === y || (x != null && y != null && Math.abs(x - y) < 1e-10 * Math.max(1, x, y));

// The measured list-head layer is a separate diagnostic and never a lexical
// assignment. If a row is missing, its lower endpoint is zero, not its point.
function project(index, row, measured) {
  const descriptor = new Map(index.sources.map(src => [src.id, src]));
  const breakdown = {};
  for (const source of row.sources) {
    const k = descriptor.get(source.id).category;
    const cat = breakdown[k] ??= { ipm_intervals: [], source_ids: [], files_count: 0 };
    cat.source_ids.push(source.id);
    cat.ipm_intervals.push(measured ? { min: source.head ?? 0, max: source.head } : { min: source.lo, max: source.hi });
    cat.files_count++;
  }
  const total = Object.keys(breakdown).reduce((s, k) => s + BASE_CATEGORY_WEIGHTS[k], 0);
  let min = 0, max = 0;
  for (const [k, cat] of Object.entries(breakdown)) {
    cat.category_weight = BASE_CATEGORY_WEIGHTS[k] / total;
    cat.category_ipm_interval = categoryIpmInterval(cat);
    const { min: lo, max: hi } = cat.category_ipm_interval;
    cat.category_interval = { min: ipmToScore(lo), max: hi == null ? 100 : ipmToScore(hi) };
    min += cat.category_weight * cat.category_interval.min;
    max += cat.category_weight * cat.category_interval.max;
  }
  min = Math.min(min, 100);
  max = Math.min(max, 100);
  const agg = aggregateIpmFromBreakdown(breakdown);
  if (!measured) {
    const ipm = agg.combined_ipm_interval;
    check(close(row.ipm[0], ipm.min) && close(row.ipm[1], ipm.max), 'Live IPM mismatch ' + row.id);
    check(close(row.F[0], min) && close(row.F[1], max), 'Live F mismatch ' + row.id);
  }
  const interval = { min, max }, score = min === max ? min : null;
  check(validIndexFrequency(score, interval), 'Invalid static frequency ' + row.id);
  return { ...agg, frequency_score: score, frequency_interval: interval, category_breakdown: breakdown };
}

export function experimentalProfile(index, lang, id, word) {
  const row = index.get(lang, id, word);
  if (!row) return null; // No edition fallback. The general-purpose index is still separately available.
  return {
    id, word: row.word, language: lang, source_profile: index.profile,
    ...project(index, row, false), observed_heads_only: project(index, row, true),
    source_observations: row.sources, A: row.A, P: row.P,
  };
}

export function checkExperiment(dir, historyPath) {
  const index = loadIndex(dir);
  const history = JSON.parse(readFileSync(historyPath, 'utf8'));
  const historical = new Map(history.rows.map(r => [r.lexeme_id, r]));
  check(historical.size === 726, 'Historical cohort');
  const controls = [], perLanguage = {};
  let lexical = 0, positive = 0, point = 0, unknown = 0, pairs = 0, finite = 0;
  for (const lang of Object.keys(index.files)) {
    const text = readFileSync(join(dir, lang + '.jsonl'), 'utf8');
    for (const line of text.trimEnd().split('\n')) {
      const row = JSON.parse(line);
      const item = experimentalProfile(index, lang, row.id, row.word);
      check(item && index.lookup(lang, row.word).some(x => x.id === row.id), 'ID or search mismatch ' + row.id);
      perLanguage[lang] = 1 + (perLanguage[lang] ?? 0);
      lexical++;
      pairs += item.source_observations.length;
      const prior = historical.get(row.id);
      if (!prior) continue;
      check(prior.recorded_word === row.word && prior.language === lang, 'History identity mismatch');
      historical.delete(row.id);
      const measured = item.observed_heads_only;
      positive += Number(measured.combined_ipm_interval.min > 0);
      point += Number(measured.combined_ipm != null);
      unknown += Number(measured.combined_ipm_interval.max == null);
      finite += Number(item.combined_ipm_interval.max != null);
      if (Object.hasOwn(history.controls, row.id)) {
        const updated = item.source_observations.find(s => s.id.includes('rnc-main-'));
        const original = Number(history.controls[row.id]);
        check(prior.historical_combined_ipm.toFixed(6) === history.controls[row.id], 'Historical IPM6 regression');
        check(close(prior.historical_combined_ipm + updated.head / 3, measured.combined_ipm), 'Updated observation not in real calculation');
        controls.push({ id: row.id, word: row.word, historical: original, new_RNC_head: updated.head,
          current_heads_only: measured.combined_ipm, lexical: item.combined_ipm_interval, F: item.frequency_interval });
      }
    }
  }
  check(!historical.size && controls.length === 4 && lexical === 14440 && pairs === 56650, 'Census');
  return { profile: index.profile, profileSha256: index.profileSha256, perLanguage, lexical, pairs,
    initial_cohort: { positive_measured_head_lower: positive, complete_measured_heads: point,
      incomplete_measured_heads: unknown, finite_lexical_intervals: finite }, controls };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [dir, lang, id, word] = process.argv.slice(2);
  if (lang === '--verify') {
    console.log(JSON.stringify(checkExperiment(dir, id)));
  } else {
    check(dir && lang && id && word, 'Usage: node calculate.mjs OUTPUT_DIR LANG ID WORD');
    const profile = experimentalProfile(loadIndex(dir), lang, id, word);
    check(profile != null, 'Not in this experimental profile');
    console.log(JSON.stringify(profile));
  }
}
