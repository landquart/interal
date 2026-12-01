import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { CATEGORY_ORDER, LANGUAGE_SOURCES } from '../js/config-frequency-sources.js';
import { validIpm } from './scoring.mjs';

export const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
export const nfc = word => word.normalize('NFC');
const folded = word => nfc(word).toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');

export async function readSourceLock(url = new URL('./source-lock.json', import.meta.url)) {
  const lock = JSON.parse(await readFile(url, 'utf8'));
  const approved = Object.entries(LANGUAGE_SOURCES).flatMap(([lang, categories]) =>
    CATEGORY_ORDER.flatMap(category => categories[category].map(source =>
      JSON.stringify([lang, category, lang + '/' + (source.file ?? source)]))));
  const locked = lock.sources.map(source => JSON.stringify([source.language, source.category, source.id]));
  if (lock.schema !== 'interal-frequency-source-lock/1' || lock.unit !== 'instances_per_million_words' ||
    lock.format !== 'ranked-word-ipm-object' || JSON.stringify(approved.sort()) !== JSON.stringify(locked.sort())) {
    throw new Error('Frequency lock must cover the approved inventory exactly');
  }
  for (const source of lock.sources) {
    if (!/^[a-f0-9]{64}$/.test(source.sha256) || !Number.isSafeInteger(source.records) || source.records < 1 ||
      !['full', 'truncated', 'unknown'].includes(source.coverage) ||
      (source.cutoffIpm !== null && (source.coverage !== 'truncated' || !validIpm(source.cutoffIpm)))) {
      throw new Error('Invalid approved frequency source ' + source.id);
    }
  }
  return lock;
}

export async function loadSource(source, forms, directory = fileURLToPath(new URL('../frequency lists/', import.meta.url))) {
  const receipt = { sourceId: source.id, sha256: source.sha256, availability: 'unavailable' };
  let bytes;
  try {
    bytes = await readFile(join(directory, source.id));
  } catch (error) {
    if (!['ENOENT', 'EACCES', 'EISDIR'].includes(error.code)) throw error;
    return { receipt: { ...receipt, reason: error.code }, rows: [] };
  }
  if (bytes.length !== source.bytes || sha256(bytes) !== source.sha256) {
    return { receipt: { ...receipt, reason: 'checksum_mismatch' }, rows: [] };
  }
  const wanted = new Set(forms.map(folded));
  const rows = [];
  const exact = new Set();
  const normalized = new Set();
  let duplicates = 0, normalizedDuplicates = 0, records = 0, malformedSpelling = 0;
  let previousIpm = Infinity, increases = 0, minimumIpm = Infinity, maximumIpm = 0;
  const data = JSON.parse(bytes);
  if (!data || Array.isArray(data) || typeof data !== 'object') throw new Error('Invalid source JSON root ' + source.id);
  for (const [rank, entry] of Object.entries(data)) {
    if (!/^\d+$/.test(rank) || !entry || Array.isArray(entry) || typeof entry !== 'object') {
      throw new Error('Invalid source record ' + source.id + '#' + rank);
    }
    const pairs = Object.entries(entry);
    if (pairs.length !== 1) throw new Error('Expected one lemma at ' + source.id + '#' + rank);
    const [[spelling, ipm]] = pairs;
    if (!spelling.trim() || !validIpm(ipm)) throw new Error('Invalid lemma/IPM at ' + source.id + '#' + rank);
    const canonical = nfc(spelling);
    const key = canonical.toLowerCase();
    if (exact.has(canonical)) duplicates++;
    if (normalized.has(key)) normalizedDuplicates++;
    exact.add(canonical);
    normalized.add(key);
    if (!/^[\p{L}\p{M}]+(?:[-'’ ][\p{L}\p{M}]+)*$/u.test(canonical)) malformedSpelling++;
    if (ipm > previousIpm) increases++;
    previousIpm = ipm;
    minimumIpm = Math.min(minimumIpm, ipm);
    maximumIpm = Math.max(maximumIpm, ipm);
    records++;
    if (wanted.has(folded(canonical))) rows.push({ rank, spelling, ipm });
  }
  if (records !== source.records) throw new Error('Source row count mismatch ' + source.id);
  return { receipt: { ...receipt, availability: 'verified', records, duplicates, normalizedDuplicates,
    malformedSpelling, increases, minimumIpm, maximumIpm }, rows };
}

export function findRows(rows, forms) {
  const exact = new Set(forms.map(nfc));
  const loose = new Set(forms.map(folded));
  return rows.filter(row => loose.has(folded(row.spelling))).map(row => ({
    ...row, match: exact.has(nfc(row.spelling)) ? 'exact' : 'case_or_diacritic_variant'
  }));
}

// Index only the already verified, requested source rows. Folding is a
// retrieval operation, never an identity or IPM allocation decision.
export function makeRowLookup(rows,{mode='scan',stats={}}={}) {
  if(!['scan','indexed'].includes(mode)) throw Error('Unknown frequency lookup mode');
  const index=new Map();
  if(mode==='indexed')for(const [i,row] of rows.entries()){
    const k=folded(row.spelling),list=index.get(k)??[];
    list.push([i,row]);index.set(k,list);
  }
  stats.indexRows=(stats.indexRows??0)+(mode==='indexed'?rows.length:0);
  return forms=>{
    stats.queries=(stats.queries??0)+1;
    if(mode==='scan'){
      stats.comparisons=(stats.comparisons??0)+rows.length;
      return findRows(rows,forms);
    }
    const exact=new Set(forms.map(nfc)),loose=new Set(forms.map(folded));
    const hits=[...loose].flatMap(k=>index.get(k)??[]).sort((a,b)=>a[0]-b[0]);
    stats.comparisons=(stats.comparisons??0)+hits.length;
    return hits.map(([,row])=>({...row,match:exact.has(nfc(row.spelling))?'exact':'case_or_diacritic_variant'}));
  };
}
