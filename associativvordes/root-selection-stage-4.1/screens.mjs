import { graphemes, internationalismFormPasses } from '../../shared/methodology-calculation.mjs';

export const INTERNATIONAL_LANGUAGES = Object.freeze(['en', 'de', 'fr', 'es', 'it', 'ru']);

// Control populations in thousands, as in the common IE calculator and methodology §119–125.
const IE_LANGUAGES = [
  ['en', 'Germanic', 1493000], ['de', 'Germanic', 133000],
  ['fr', 'Romance', 334000], ['es', 'Romance', 561000], ['it', 'Romance', 66000],
  ['ru', 'Slavic', 210000], ['el', 'Hellenic', 13500], ['hi', 'Indo-Aryan', 611000],
  ['fa', 'Iranian', 82000],
];
export const TOTAL_IE_SPEAKERS = IE_LANGUAGES.reduce((total, [, , speakers]) => total + speakers, 0);

const RUSSIAN_ROMANIZATION = {
  а: 'a', б: 'b', в: 'v', г: 'g', д: 'd', е: 'e', ё: 'e', ж: 'zh', з: 'z',
  и: 'i', й: 'j', к: 'k', л: 'l', м: 'm', н: 'n', о: 'o', п: 'p', р: 'r',
  с: 's', т: 't', у: 'u', ф: 'f', х: 'h', ц: 'c', ч: 'ch', ш: 'sh', щ: 'shch',
  ъ: '', ы: 'y', ь: '', э: 'e', ю: 'yu', я: 'ya',
};

function normalizedForm(value) {
  return Array.from(value.normalize('NFC').toLowerCase(), char => RUSSIAN_ROMANIZATION[char] ?? char)
    .join('').normalize('NFD').replace(/[^a-z0-9]/gu, '');
}

function levenshtein(left, right) {
  let previous = Array.from({ length: right.length + 1 }, (_, index) => index);
  for (const [index, character] of left.entries()) {
    const current = [index + 1];
    for (const [column, other] of right.entries()) {
      current.push(Math.min(previous[column + 1] + 1, current[column] + 1,
        previous[column] + Number(character !== other)));
    }
    previous = current;
  }
  return previous[right.length];
}

export function compareFullForms(word, form) {
  const left = normalizedForm(word);
  const right = normalizedForm(form);
  const distance = levenshtein(graphemes(left), graphemes(right));
  return { left, right, distance, passes: internationalismFormPasses(left, right, distance) };
}

// A language can be ruled out only by a documented assessment of its alternatives.
export function screenInternationalism(word, partOfSpeech, reviewed = {}) {
  const languages = INTERNATIONAL_LANGUAGES.map(language => {
    const row = reviewed[language];
    const alternatives = (row?.alternatives ?? []).map(item => {
      const comparison = compareFullForms(word, item.form);
      return {
        ...item,
        comparison,
        qualifies: comparison.passes && item.partOfSpeech === partOfSpeech && item.equivalent === true,
      };
    });
    const status = alternatives.some(item => item.qualifies) ? 'pass'
      : row?.complete ? 'fail' : 'unknown';
    return { language, status, alternatives, evidence: row?.evidence ?? [] };
  });
  const minimum = languages.filter(row => row.status === 'pass').length;
  const maximum = languages.filter(row => row.status !== 'fail').length;
  return { outcome: minimum >= 5 ? 'pass' : maximum < 5 ? 'fail' : 'unknown', minimum, maximum, languages };
}

export function screenCommonIE(reviewed = {}) {
  let weightedMinimum = 0;
  let weightedMaximum = 0;
  const supported = new Set();
  const possible = new Set();
  const languages = IE_LANGUAGES.map(([language, group, speakers]) => {
    const row = reviewed.languages?.[language];
    const similarity = row?.noCorrespondence === true ? 0
      : row?.graphic !== undefined ? (row.graphic + row.phonetic) / 2 : null;
    weightedMinimum += (similarity ?? 0) * speakers;
    weightedMaximum += (similarity ?? 1) * speakers;
    if (similarity >= 0.4 && row?.cognate === true) supported.add(group);
    if ((similarity === null || similarity >= 0.4) && row?.cognate !== false) possible.add(group);
    return { language, group, similarity, cognate: row?.cognate ?? null, evidence: row?.evidence ?? [] };
  });
  const minimum = weightedMinimum / TOTAL_IE_SPEAKERS * 100;
  const maximum = weightedMaximum / TOTAL_IE_SPEAKERS * 100;
  const checks = Object.fromEntries(['semantics', 'wordFormation', 'conflicts'].map(key => [key, reviewed[key]?.outcome ?? 'unknown']));
  const fails = Object.values(checks).includes('fail') || maximum < 40 || possible.size < 2;
  const complete = languages.every(row => row.similarity !== null);
  const passes = complete && minimum >= 40 && supported.size >= 2 && Object.values(checks).every(value => value === 'pass');
  return {
    outcome: fails ? 'fail' : passes ? 'pass' : 'unknown', pi: complete ? minimum : null,
    minimum, maximum, supportedGroups: [...supported], possibleGroups: [...possible],
    checks, languages, reviewEvidence: Object.values(reviewed).flatMap(row => row?.evidence ?? []),
  };
}
