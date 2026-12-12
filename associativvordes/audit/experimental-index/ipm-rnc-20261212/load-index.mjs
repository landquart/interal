/**
 * Atomic read-only loader for the experimental RNC migration export.
 * No browser or production calculator uses this entry point.
 */
import { createHash } from 'node:crypto';
import { closeSync, constants, fstatSync, openSync, readSync, realpathSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SCHEMA = 'interal-ipm-index/1';
const PROFILE = 'rnc-main-426191860-20261212+lexique383.1';
const LEX383 = 'fr/lexique383.livres.lemma.cleaned_ipm6.json';
const BOOK_SHA = 'da34b16b3f3b047e8425e95d1fc7859f4b5488820011c11412a4810cb6cbb9dd';
const BOOK_IDS = '8a9d23f1775882403faa92577a270c04dbf649018551c05d871e3b81bfd2ca1b';

const LANGS = Object.freeze(['de', 'en', 'es', 'fr', 'it', 'ru']);
const WEIGHT = Object.freeze({ mixed: 1, normative: 3, subtitles: 3, web: 3 });
const RNC_SHA = '78ac2738ec349b8a8fb4135aa927bc044861a35411cf70796c5a7d37e0e2ad2d';
const D344_RNC = 'ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json';
const RNC = 'ru/observations/rnc-main-426191860-20261212.ipm6.json';
// The unchanged IDs, categories and digests come from the D344 ipm_source table,
// not from the untrusted export manifest. The sole substitution is RNC.
const D344_SOURCES = [
  ["de/deu_lemma_rank_word_ipm_corrected.json", "de", "normative", "7113e72906e724258c9ecca566e91e23a3ff47276b401bd6b85ac80ac1995f02"],
  ["de/dlexdb.lemma.cleaned_ipm6.json", "de", "normative", "250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4"],
  ["de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "de", "subtitles", "44b5d174152fecb46ebe1728ccfef4a1fdae45bbbfec1cdf94692c48478f463a"],
  ["de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json", "de", "web", "9e32550e4c092ff54b8a89dcd678a8bf5ebb5450856fda88c666871996f90e80"],
  ["en/bnc-clean2.lemmatized_spacy_ipm6.json", "en", "normative", "ebbe9f84d52ea820c5ed2e7bb6a8cf552573290fb1e1afccfd09097e2ff5416d"],
  ["en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "en", "subtitles", "b4bc17017eef3bb5ea980fadcd1a51c05ea21aded94b190c33e13c56612ef165"],
  ["en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "en", "subtitles", "33be14c25a54d1f488eae7cb4c9511cac2b756b4cd17077f7a22c914895f3357"],
  ["en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json", "en", "web", "16758afe9ae21a05dc22af24515c6429489927fc9931e136c9422f96e062e619"],
  ["es/corpes_xxi.lemma.cleaned_ipm6.json", "es", "normative", "75b69c18208199fb3a390abb448c06482311c06ce7b360d036af8dae6b464d34"],
  ["es/es_wordlist.lemmatized_stanza_ipm6.json", "es", "mixed", "1b5ef83ef418ca09cfc4e1c66fc0ae4e3108e59c547291eaff3b7474004a5c7e"],
  ["es/hermit_2016_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "es", "subtitles", "c75f66beddb023b9972045db563ecdaff043de29ad5d1a262cd2dc160a59722e"],
  ["es/hermit_2018_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "es", "subtitles", "af60bf52c5c18947c38a670a4ad4294e31c8ecec2f1e46051120df2b91a98a3c"],
  ["es/lifcach_1.1_all.lemma.cleaned_ipm6.json", "es", "mixed", "a5d47cefb29d1a2b7ecbf909bbb32cc0528829fc9bcce5a33a942917e5f64d01"],
  ["fr/hermit_2018_fr_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "fr", "subtitles", "4a3fefd17b33d9b2474ce784e6fe77f99bb453f32f45ae7914d007b6146fcab4"],
  ["fr/lexik.wikipedia.lemma.cleaned_ipm6.json", "fr", "web", "9418db4eb0bcd40d51b72bca600e126c6ceccdccf009f5c12e87485f97f2cc3f"],
  ["fr/lexique383.livres.lemma.cleaned_ipm6.json", "fr", "normative", "c8fde28c6ba2d1c77b85ef58d0a84f0914616e13fea706c080d8a16685464671"],
  ["fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json", "fr", "web", "09de70450141e70237837a9bf4df91b18b4e3e22322c61e96bcdab31e5064f2c"],
  ["it/hermit_2016_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "it", "subtitles", "658b599052878e2f2be0b1b8d5418dfb2abc3690d218ba153d59c3ad95ea7a3b"],
  ["it/hermit_2018_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json", "it", "subtitles", "f80bbeab568e5f6ac5efa5f584ec624fd18c03f7a56e7115f87b9384f3ecc615"],
  ["it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json", "it", "web", "08d43bfd30b135f6df2498bb595b1891b1e2f7352ad095a6ef293c420de023cb"],
  ["ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json", "ru", "subtitles", "557f5a480978ccdf66e7cf69747047c479f12f42fb42a3fe77c22f4470c9b577"],
  ["ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json", "ru", "normative", "c832651af893bba8ec251af4c18991c2da609850590d66bf8025d077b48911c2"],
  ["ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json", "ru", "web", "f9a73eab077e8b157cc963b24436147c7c1531b88efe0433323d6b89025e3276"],
];

// Both the count and the ordered identity digest are pinned against the
// validated pre-migration SQLite, not self-reported by profiles.json.
const IDENTITY = Object.freeze({
  de: Object.freeze({ rows: 2187, sha256: '7e8667f71a9a88a820ef331f4600c7e6917e3db9fd04999bd7c2ddf3881648e2' }),
  en: Object.freeze({ rows: 2898, sha256: '4884df0645c8053421a1cb7d1e904ac02db582957b116322a3c47b12455d4d08' }),
  es: Object.freeze({ rows: 2952, sha256: '7643f4a1816972d1b64ba4c775b77b37ffa5a80ab7d0d688c8ee58269f387cc2' }),
  fr: Object.freeze({ rows: 2341, sha256: 'ca485fe1615d72f053b357c0ed840519f552852b7350e8d334de23183609baa5' }),
  it: Object.freeze({ rows: 2322, sha256: 'd5f12140fd50f49f561d58061df52f2fff94b6e8c2b121467c58a6c6c94ac4d2' }),
  ru: Object.freeze({ rows: 1740, sha256: 'ea22b37a382945478575479db283cef92a55c60b4c45f2ce334fef63231471b9' }),
});
// The positive ID set is separately pinned: a measured tag count may equal
// its head, but neither a shared label nor a grammar count licenses an ID.
const POS_IDS_SHA = "311d3225270ea65269b57bf5d95151c02fef94057a07dfd91fedb0f8ff4b976e";
export const productionIndependentContract = Object.freeze({
  schema: SCHEMA,
  profile: PROFILE,
  languages: LANGS,
  sources: Object.freeze(D344_SOURCES.map(([id, lang, category, sha256]) => Object.freeze({
    id: id === D344_RNC ? RNC : id,
    lang,
    category,
    sha256: id === D344_RNC ? RNC_SHA : sha256,
  }))),
  lexemes: 14440,
  pairs: 56650,
  lockedRncData: true,
  identity: IDENTITY,
});

const decoder = new TextDecoder('utf-8', { fatal: true });
const inNumber = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const inSha = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const own = (value, key) => Object.hasOwn(value, key);
const frozenScore = bounds => Array.isArray(bounds) && bounds.length === 2 && bounds.every(x => x === null);
const normWord = word => word.normalize('NFC');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const byText = (a, b) => a < b ? -1 : a > b ? 1 : 0;
function need(condition, reason) {
  if (!condition) throw new Error(reason);
}
function getObject(value) {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
function identicalKeys(object, keys) {
  return getObject(object) && Object.keys(object).length === keys.length && keys.every(k => own(object, k));
}
function readBounded(path, maxBytes) {
  const fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW);
  try {
    const stat = fstatSync(fd);
    need(stat.isFile() && stat.size <= maxBytes, 'Invalid index file size/type: ' + path);
    const bytes = Buffer.allocUnsafe(stat.size + 1);
    let offset = 0;
    while (offset < bytes.length) {
      const n = readSync(fd, bytes, offset, bytes.length - offset, null);
      if (!n) break;
      offset += n;
    }
    need(offset === stat.size, 'Index file modified during read: ' + path);
    return bytes.subarray(0, offset);
  } finally { closeSync(fd); }
}

const bits = new DataView(new ArrayBuffer(8));
const ZERO = Object.freeze([0n, 1n]);
function gcd(x, y) {
  while (y) [x, y] = [y, x % y];
  return x;
}
function reduce(n, d) {
  if (!n) return ZERO;
  const g = gcd(n, d);
  return [n / g, d / g];
}
// Exact binary64 fraction, including subnormal values.
function ratio(value) {
  if (value === 0) return ZERO;
  bits.setFloat64(0, value);
  const x = bits.getBigUint64(0);
  const exponent = Number((x >> 52n) & 0x7ffn);
  const frac = x & 0xfffffffffffffn;
  const power = BigInt(exponent > 0 ? exponent - 1075 : -1074);
  const mantissa = exponent > 0 ? (1n << 52n) + frac : frac;
  return power >= 0n ? [mantissa << power, 1n] : reduce(mantissa, 1n << -power);
}
function add([an, ad], [bn, bd]) {
  if (!an) return [bn, bd];
  if (!bn) return [an, ad];
  const g = gcd(ad, bd);
  return reduce(an * (bd / g) + bn * (ad / g), (ad / g) * bd);
}
function cmp(x, [rn, rd]) {
  if (x === Infinity) return 1;
  const [xn, xd] = ratio(x);
  const delta = xn * rd - rn * xd;
  return delta < 0n ? -1 : delta > 0n ? 1 : 0;
}
function adjacent(x, up) {
  if (x === 0) return up ? Number.MIN_VALUE : 0;
  bits.setFloat64(0, x);
  bits.setBigUint64(0, bits.getBigUint64(0) + (up ? 1n : -1n));
  return bits.getFloat64(0);
}
function outward(exact, estimate, upper) {
  if (exact[0] === 0n) return 0;
  let v = Math.min(estimate, Number.MAX_VALUE);
  for (let i = 0; i < 128; i++) {
    const at = cmp(v, exact);
    if (at === 0) return v;
    if (upper ? at < 0 : at > 0) {
      v = adjacent(v, upper);
      continue;
    }
    const candidate = adjacent(v, !upper);
    if (candidate === v || (upper ? cmp(candidate, exact) < 0 : cmp(candidate, exact) > 0)) return v;
    v = candidate;
  }
  throw new Error('Weighted IPM endpoint conversion did not converge');
}
const logF = v => Math.min(100, 100 * Math.log10(1 + v) / Math.log10(301));
const nearby = (a, b) => Math.abs(a - b) <= 16 * Number.EPSILON * Math.max(1, Math.abs(a), Math.abs(b));

/** Weights for categories present in that language, then category mean before F. */
export function calculateIntervals(sources) {
  need(Array.isArray(sources) && sources.length > 0, 'Empty source roster');
  const groups = new Map();
  for (const { category, lo, hi } of sources) {
    need(typeof category === 'string' && own(WEIGHT, category), 'Unknown frequency category');
    need(inNumber(lo) && (hi === null || inNumber(hi) && hi >= lo), 'Invalid source interval');
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push([lo, hi]);
  }
  const weights = [...groups.keys()].reduce((s, category) => s + WEIGHT[category], 0);
  const estimate = [0, 0];
  const exact = [ZERO, ZERO];
  const frequency = [0, 0];
  for (const [category, intervals] of [...groups].sort(([a],[b]) => byText(a,b))) {
    const w = WEIGHT[category] / weights;
    for (let i = 0; i < 2; i++) {
      if (intervals.some(iv => iv[i] === null)) {
        exact[i] = null;
        frequency[i] += 100 * w;
        continue;
      }
      // Divide before summing to avoid overflow with large finite bounds.
      const mean = intervals.reduce((acc, iv) => acc + iv[i] / intervals.length, 0);
      frequency[i] += w * logF(mean);
      if (exact[i] !== null) {
        estimate[i] += w * mean;
        const [n,d] = intervals.reduce((acc, iv) => add(acc, ratio(iv[i])), ZERO);
        exact[i] = add(exact[i], reduce(n * BigInt(WEIGHT[category]), d * BigInt(weights * intervals.length)));
      }
    }
  }
  return {
    ipm: exact.map((x, i) => x === null ? null : outward(x, estimate[i], i === 1)),
    F: frequency.map(value => Math.min(100, value)),
  };
}

function checkManifest(raw, contract) {
  const manifest = JSON.parse(decoder.decode(raw));
  need(getObject(manifest) && manifest.schema === contract.schema && manifest.profile === contract.profile, 'Unapproved index schema/profile');
  need(identicalKeys(manifest.files, contract.languages), 'Index manifest must name exactly the locked languages');
  const expected = new Map(contract.sources.map(s => [s.id, s]));
  need(Array.isArray(manifest.sources) && manifest.sources.length === expected.size, 'Incomplete source manifest');
  const seen = new Map();
  for (const source of manifest.sources) {
    need(getObject(source) && typeof source.id === 'string', 'Malformed source manifest entry');
    const lock = expected.get(source.id);
    need(lock && !seen.has(source.id), 'Unexpected/duplicate source: ' + source.id);
    need(source.lang === lock.lang && source.category === lock.category && inSha(source.sha256) &&
         (lock.sha256 === null || source.sha256 === lock.sha256), 'Source metadata/sha drift: ' + source.id);
    seen.set(source.id, Object.freeze({ id: source.id, lang: source.lang, category: source.category, sha256: source.sha256 }));
  }
  const files = Object.create(null);
  for (const lang of contract.languages) {
    const f = manifest.files[lang];
    const lockedRows = contract.identity?.[lang]?.rows;
    need(getObject(f) && Number.isSafeInteger(f.rows) && f.rows > 0 && inSha(f.sha256) &&
      (lockedRows === undefined || lockedRows === f.rows), 'Invalid shard lock: ' + lang);
    files[lang] = Object.freeze({ rows: f.rows, sha256: f.sha256 });
  }
  return { profile: manifest.profile, sources: seen, files: Object.freeze(files) };
}

function checkRow(row, lang, roster, expectedCount) {
  need(identicalKeys(row, ['id', 'word', 'lang', 'sources', 'ipm', 'F', 'A', 'P']) && row.lang === lang && typeof row.word === 'string' && row.word.trim().length > 0 &&
       typeof row.id === 'string' && /^(?:et11|s642|stage42):lexeme:[^\x00-\x20]+$/.test(row.id), 'Invalid lexeme identity');
  need(Array.isArray(row.sources) && row.sources.length === expectedCount, 'Incomplete lexeme source coverage: ' + row.id);
  const ids = new Set();
  const inputs = [];
  for (const observed of row.sources) {
    need(identicalKeys(observed, ['id', 'lo', 'hi', 'point', 'head', 'status']) && typeof observed.id === 'string', 'Invalid per-lexeme source');
    const source = roster.get(observed.id);
    need(source && source.lang === lang && !ids.has(source.id), 'Unexpected/duplicate per-lexeme source: ' + row.id);
    ids.add(source.id);
    const { lo, hi, point, head, status } = observed;
    need(inNumber(lo) && (hi === null || inNumber(hi) && hi >= lo) &&
      (point === null || (inNumber(point) && hi !== null && point === lo && point === hi)) &&
      (head === null || inNumber(head)) && typeof status === 'string' && status.trim().length > 0,
    'Invalid interval/point/head/status: ' + row.id + ' ' + source.id);
    inputs.push({ category: source.category, lo, hi });
  }
  const calc = calculateIntervals(inputs);
  need(Array.isArray(row.ipm) && row.ipm.length === 2 &&
       row.ipm[0] === calc.ipm[0] && row.ipm[1] === calc.ipm[1],
       'Weighted IPM contract mismatch: ' + row.id);
  need(Array.isArray(row.F) && row.F.length === 2 && row.F.every(v => inNumber(v) && v <= 100) &&
       row.F[0] <= row.F[1] && row.F.every((v, i) => nearby(v, calc.F[i])),
       'Frequency F contract mismatch: ' + row.id);
  need(frozenScore(row.A) && frozenScore(row.P), 'Export must not invent A or P: ' + row.id);
  return Object.freeze({
    ...row,
    ipm: Object.freeze(row.ipm),
    F: Object.freeze(row.F),
    A: Object.freeze(row.A),
    P: Object.freeze(row.P),
    sources: Object.freeze(row.sources.map(Object.freeze)),
  });
}

const rncIpm = (count, tokens) => {
  const den = BigInt(tokens);
  return Number((2n * BigInt(count) * 1000000000000n + den) / (2n * den)) / 1e6;
};

function readRncEvidence(dir, manifest) {
  const bytes = readBounded(join(dir, RNC), 4 * 1024 * 1024);
  need(sha(bytes) === manifest.sources.get(RNC).sha256, 'RNC evidence SHA-256 mismatch');
  const source = JSON.parse(decoder.decode(bytes));
  need(source.schema === 'interal-targeted-lemma-counts/1' && source.source === RNC &&
       source.tokens === 426191860 && source.texts === 140695 &&
       source.preferred_analyses === true && source.complete_vocabulary === false &&
       getObject(source.observations), 'Wrong RNC source provenance/scope');
  const forId = new Map();
  for (const [head, obs] of Object.entries(source.observations)) {
    need(head.length && Number.isSafeInteger(obs.count) && obs.count >= 0 &&
         obs.count <= source.tokens && inNumber(obs.ipm) && Array.isArray(obs.ids) && obs.ids.length,
         'Invalid evidence head/count/ID scope: ' + head);
    need(rncIpm(obs.count, source.tokens) === obs.ipm, 'RNC count/IPM mismatch: ' + head);
    need(obs.count !== 0 || obs.zero_control === 22 || obs.zero_control === 23,
         'RNC zero lacks independent control: ' + head);
    for (const id of obs.ids) {
      need(typeof id === 'string' && !forId.has(id), 'Duplicate or invalid RNC evidence link: ' + id);
      forId.set(id, obs);
    }
  }
  need(forId.size === manifest.files.ru.rows, 'RNC evidence identity count mismatch');
  return forId;
}

/** Read one complete generation or fail closed; an older cache never hides bad new bytes. */
export function createIndexLoader(contract = productionIndependentContract) {
  let cached = null;
  return function load(outputDir) {
    const dir = realpathSync(outputDir);
    const indexPath = join(dir, 'profiles.json');
    const profileBytes = readBounded(indexPath, 256 * 1024);
    const profileSha256 = sha(profileBytes);
    const manifest = checkManifest(profileBytes, contract);
    const payloads = new Map();
    for (const lang of contract.languages) {
      const payload = readBounded(join(dir, lang + '.jsonl'), 64 * 1024 * 1024);
      need(sha(payload) === manifest.files[lang].sha256, 'Shard SHA-256 mismatch: ' + lang);
      payloads.set(lang, payload);
    }
    // Check the separately pinned evidence file even on a cache hit.
    const bookChecks = [];
    if (contract === productionIndependentContract) {
      const bookBytes = readBounded(join(dir,'lexique383-book-heads.json'), 128 * 1024);
      need(sha(bookBytes) === BOOK_SHA, 'Lexique book witness SHA-256 mismatch');
    }
    const rncEvidence = contract.lockedRncData ? readRncEvidence(dir, manifest) : null;
    need(sha(readBounded(indexPath, 256 * 1024)) === profileSha256, 'Profile changed during load; retry the generation');
    // Recheck the file hashes even on cache hits. Only validated identical bytes
    // are eligible for reuse, keyed by directory plus manifest SHA-256.
    if (cached?.dir === dir && cached.index.profileSha256 === profileSha256) return cached.index;

    const allIds = new Set(), byLang = new Map(), byWord = new Map(), tagged = [];
    const counts = new Map(contract.languages.map(l => [l, 0]));
    for (const src of manifest.sources.values()) counts.set(src.lang, counts.get(src.lang) + 1);
    let pairs = 0;
    for (const lang of contract.languages) {
      const rows = new Map(), wordRows = new Map();
      const lines = decoder.decode(payloads.get(lang)).split('\n');
      if (lines.at(-1) === '') lines.pop();
      need(lines.length === manifest.files[lang].rows, 'Shard row count mismatch: ' + lang);
      for (const line of lines) {
        const row = checkRow(JSON.parse(line), lang, manifest.sources, counts.get(lang));
        if (lang === 'fr' && contract === productionIndependentContract) {
          const book = row.sources.find(src => src.id === LEX383);
          if (book.status === 'lexique383_explicit_published_head_zero' || book.point === 0 || book.head === 0) {
            need(book.status === 'lexique383_explicit_published_head_zero' && book.point === 0 && book.head === 0,
                 'Unlicensed French book point: ' + row.id);
            bookChecks.push(JSON.stringify([row.id,row.word]));
          }
        }
        if (lang === 'ru' && rncEvidence) {
          const obs = rncEvidence.get(row.id);
          const normative = row.sources.find(src => src.id === RNC);
          need(obs && normative && normative.head === obs.ipm,
               'RNC evidence head mismatch: ' + row.id);
          // A whole-lemma head cannot on its own establish a positive point
          // frequency for a lexeme (a particular scope/part of speech).
          need(normative.point === null ||
               (normative.point === 0 && obs.count === 0) ||
               (obs.grammar && Number.isSafeInteger(obs.grammar.count) &&
                 obs.grammar.count > 0 && obs.grammar.count <= obs.count &&
                 normative.point === rncIpm(obs.grammar.count, 426191860)),
               'RNC head value is not a lexical point: ' + row.id);
          if (normative.point > 0) tagged.push(row.id);
          if (contract === productionIndependentContract && normative.point === null) {
            need(normative.lo === 0 && normative.hi === obs.ipm && obs.count > 0,
                 'Unlicensed head allocation: ' + row.id);
          }
        }
        need(!allIds.has(row.id), 'Duplicate canonical lexeme ID: ' + row.id);
        allIds.add(row.id);
        rows.set(row.id, row);
        const key = normWord(row.word);
        if (!wordRows.has(key)) wordRows.set(key, []);
        wordRows.get(key).push(row);
        pairs += row.sources.length;
      }
      const lock = contract.identity?.[lang];
      if (lock) {
        const identityHash = createHash('sha256');
        for (const [id, row] of [...rows.entries()].sort(([a],[b]) => byText(a,b))) {
          identityHash.update(JSON.stringify([id, row.word]) + '\n');
        }
        need(identityHash.digest('hex') === lock.sha256, 'Lexeme identity inventory drift: ' + lang);
      }
      for (const a of wordRows.values()) Object.freeze(a.sort((x, y) => byText(x.id, y.id)));
      byLang.set(lang, rows);
      byWord.set(lang, wordRows);
    }
    need(allIds.size === contract.lexemes && pairs === contract.pairs, 'Index lexeme/source-pair census drift');
    if (contract === productionIndependentContract) {
      need(sha(bookChecks.sort(byText).join('\n') + '\n') === BOOK_IDS, 'Lexique head identity drift');
      need(sha(tagged.sort(byText).join('\n') + '\n') === POS_IDS_SHA, 'POS identity evidence drift');
    }
    const empty = Object.freeze([]);
    const index = Object.freeze({
      profile: manifest.profile,
      profileSha256,
      sources: Object.freeze([...manifest.sources.values()]),
      files: manifest.files,
      lexemes: allIds.size,
      sourcePairs: pairs,
      get(lang, id, word) {
        const row = byLang.get(lang)?.get(id);
        return row && (word === undefined || (typeof word === 'string' && normWord(word) === normWord(row.word))) ? row : null;
      },
      lookup(lang, word) {
        return typeof word === 'string' ? byWord.get(lang)?.get(normWord(word)) ?? empty : empty;
      },
    });
    cached = { dir, index };
    return index;
  };
}

export const loadIndex = createIndexLoader();

function run(argv) {
  need(argv.length === 1 || argv.length === 4, 'Usage: node load-index.mjs OUTPUT_DIR [lang lexeme_id word]');
  const [dir, lang, id, word] = argv;
  const { get, lookup: _, ...metadata } = loadIndex(dir);
  if (argv.length === 1) return metadata;
  const row = get(lang, id, word);
  need(row, 'Lexeme not found for the exact language, ID and word');
  return { profile: metadata.profile, profileSha256: metadata.profileSha256, row };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    process.stdout.write(JSON.stringify(run(process.argv.slice(2))) + '\n');
  } catch (error) {
    process.stderr.write('Experimental IPM index: ' + error.message + '\n');
    process.exitCode = 1;
  }
}
