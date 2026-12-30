import { graphemes, internationalismFormPasses, METHODOLOGY_VERSION } from '../shared/methodology-calculation.mjs';
import { normalizeLanguageSource } from '../associativvordes/js/language-source-descriptor.js';
import { LANGUAGE_SOURCES, CATEGORY_ORDER } from '../associativvordes/js/config-frequency-sources.js';

const LANGUAGES = [
  { code: 'en', name: { ru: 'Английский', en: 'English' }, group: 'Germanic' },
  { code: 'de', name: { ru: 'Немецкий', en: 'German' }, group: 'Germanic' },
  { code: 'fr', name: { ru: 'Французский', en: 'French' }, group: 'Romance' },
  { code: 'es', name: { ru: 'Испанский', en: 'Spanish' }, group: 'Romance' },
  { code: 'it', name: { ru: 'Итальянский', en: 'Italian' }, group: 'Romance' },
  { code: 'ru', name: { ru: 'Русский', en: 'Russian' }, group: 'Slavic' }
];

function buildFrequencySources() {
  const base = '../associativvordes/frequency%20lists';
  return Object.fromEntries(Object.entries(LANGUAGE_SOURCES || {}).map(([lang, categories]) => [
    lang,
    CATEGORY_ORDER.flatMap(category => (categories[category] || []).map(source => {
      const { fileName, optional } = normalizeLanguageSource(category, source);
      return { url: `${base}/${lang}/${encodeURIComponent(fileName)}`, optional };
    }))
  ]));
}
const FREQUENCY_SOURCES = buildFrequencySources();
function hasFrequencyConfiguration() { return LANGUAGES.every(lang => Array.isArray(FREQUENCY_SOURCES[lang.code]) && FREQUENCY_SOURCES[lang.code].length > 0); }

const frequencyCache = new Map();
const MAX_FREQUENCY_ENTRIES_PER_SOURCE = 100000;
const I18N = {
  ru: {
    title: 'Интернационализмы', lead: '', params: 'Параметры слова', word: 'Слово в Интерaле', pos: 'Часть речи', noun: 'существительное', adjective: 'прилагательное', verb: 'глагол', adverb: 'наречие', semanticConfirmed: 'Подтверждено, что найденные формы имеют то же значение', semanticRequired: 'Семантическое соответствие обязательно.',
    evidence: 'Языковое покрытие', result: 'Итог', card: 'JSON-карточка', check: 'Проверить', json: 'Сформировать JSON-карточку', copy: 'Скопировать', download: 'Скачать',
    table: { language: 'Язык', form: 'Форма', distance: 'D — расстояние Левенштейна', passed: 'Проходит', translation: 'Перевод', source: 'Источник', match: 'Тип' },
    coverage: 'Покрытие', required: 'Минимум', decision: 'Решение', accept: 'ПРИНЯТО', reject: 'НЕ ПРИНЯТО', reasonOk: 'Критерий 5/6 выполнен. Для формы длиной до 3 символов требуется точное совпадение: D = 0. Для формы длиной от 4 символов требуются D ≤ 2 и D/L ≤ 0,25; L — длина большей формы.', reasonBad: 'Недостаточное покрытие контрольных языков.',
    loadingLists: 'Загрузка частотных списков...', searching: 'Поиск форм...', frequencySource: 'частотный список', manualSource: 'вручную', noForm: 'не найдено', searchError: 'Не удалось загрузить частотные списки. Формы можно ввести вручную.', configError: 'Конфигурация частотных источников не загружена. Введите формы вручную; автоматический результат недоступен.', manualMode: 'ручное переопределение', autoMode: 'авто', resetAria: 'Сбросить', resetConfirm: 'Сбросить введённые данные? Это действие нельзя отменить.', jsonModuleUnavailable: 'Модуль создания JSON-карточек не загружен. Перезагрузите страницу.', buildingCard: 'Сборка карточки...', buttonError: 'Ошибка',
    jsonCard: { close: 'Закрыть JSON-карточку', title: 'JSON-карточка', useAuthor: 'Указать авторство', authorName: 'Имя или ник', contactType: 'Тип контакта', contact: 'Контакт', rememberAuthor: 'Запомнить для следующих карточек', clearSavedAuthor: 'Удалить сохранённые данные', generate: 'Сгенерировать карточку', generating: 'Генерация...', output: 'Готовый JSON', copy: 'Скопировать JSON-карточку', copied: 'JSON-карточка скопирована', copiedTitle: 'Скопировано', download: 'Скачать JSON-карточку', empty: 'Сначала сгенерируйте JSON-карточку.', unavailable: 'JSON-карточка доступна только после успешной проверки.' }
  },
  en: {
    title: 'Internationalisms', lead: '', params: 'Word parameters', word: 'Interal word', pos: 'Part of speech', noun: 'noun', adjective: 'adjective', verb: 'verb', adverb: 'adverb', semanticConfirmed: 'The matched forms are confirmed to have the same meaning', semanticRequired: 'Semantic correspondence is required.',
    evidence: 'Language coverage', result: 'Decision', card: 'JSON card', check: 'Check', json: 'Generate JSON card', copy: 'Copy', download: 'Download',
    table: { language: 'Language', form: 'Form', distance: 'D — Levenshtein distance', passed: 'Passes', translation: 'Translation', source: 'Source', match: 'Match' },
    coverage: 'Coverage', required: 'Required', decision: 'Decision', accept: 'ACCEPTED', reject: 'NOT ACCEPTED', reasonOk: 'The 5/6 criterion is met. Forms up to 3 characters require an exact match: D = 0. Forms of 4 or more characters require D ≤ 2 and D/L ≤ 0.25; L is the longer form’s length.', reasonBad: 'Insufficient control-language coverage.',
    loadingLists: 'Loading frequency lists...', searching: 'Searching forms...', frequencySource: 'frequency list', manualSource: 'manual', noForm: 'not found', searchError: 'Could not load frequency lists. Forms can be entered manually.', configError: 'Frequency-source configuration is not loaded. Enter forms manually; the automatic result is unavailable.', manualMode: 'manual override', autoMode: 'auto', resetAria: 'Reset', resetConfirm: 'Reset entered data? This action cannot be undone.', jsonModuleUnavailable: 'The JSON card module is unavailable. Reload the page.', buildingCard: 'Building card...', buttonError: 'Error',
    jsonCard: { close: 'Close JSON card', title: 'JSON card', useAuthor: 'Add authorship', authorName: 'Name or nickname', contactType: 'Contact type', contact: 'Contact', rememberAuthor: 'Remember for future cards', clearSavedAuthor: 'Delete saved data', generate: 'Generate card', generating: 'Generating...', output: 'Generated JSON', copy: 'Copy JSON card', copied: 'JSON card copied', copiedTitle: 'Copied', download: 'Download JSON card', empty: 'Generate the JSON card first.', unavailable: 'The JSON card is available only after a successful check.' }
  }
};

function emptyLangMap(value) { return Object.fromEntries(LANGUAGES.map(({ code }) => [code, value])); }
function getDefaultState() { return { word: '', part_of_speech: 'noun', semanticConfirmed: false, evidence: {}, autoPassed: {}, manualOverride: {}, matchMeta: {}, isSearching: false, evidenceOpen: false, checked: false }; }
let state = getDefaultState();
let activeRunId = 0;
function setButtonStatus(selector, text, disabled = true, options = {}) { return window.InteralButtonStatus?.setButtonStatus(selector, text, disabled, options) ?? false; }
function nextRunId() { activeRunId += 1; return activeRunId; }
function invalidateActiveRuns() { activeRunId += 1; }
function isCurrentRun(runId) { return runId === activeRunId; }
function currentLang() { return localStorage.getItem('interal.lang') === 'en' ? 'en' : 'ru'; }
function setLang(lang) { localStorage.setItem('interal.lang', lang); document.documentElement.lang = currentLang(); render(); }
function currentTheme() { return localStorage.getItem('interal.theme') === 'dark' ? 'dark' : 'light'; }
function toggleTheme() { localStorage.setItem('interal.theme', currentTheme() === 'dark' ? 'light' : 'dark'); render(); }
function t(path) { return path.split('.').reduce((obj, key) => obj?.[key], I18N[currentLang()]) ?? path; }
function langName(code) { return LANGUAGES.find(l => l.code === code)?.name[currentLang()] || code; }
function byId(id) { return document.getElementById(id); }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch])); }
const CARDS_API_ENDPOINT = location.hostname === 'landquart.github.io' ? 'https://interal.vercel.app/api/cards' : '/api/cards';
async function createCardOnServer(card) {
  if (!window.InteralJsonCards) throw new Error(t('jsonModuleUnavailable'));
  return window.InteralJsonCards.createCardOnServer(card, { section: 'internationalismes', title: card?.interal?.word || card?.title, category: card?.vord_type || 'in', endpoint: CARDS_API_ENDPOINT });
}
function downloadJson(filename, text) { const blob = new Blob([text], { type: 'application/json;charset=utf-8' }); const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url); }
function copyText(text) { navigator.clipboard?.writeText(text).catch(() => {}); }

function renderChrome() {}
function levenshtein(a, b) { a = graphemes(a); b = graphemes(b); const dp = Array.from({ length: a.length + 1 }, (_, i) => [i]); for (let j = 1; j <= b.length; j++) dp[0][j] = j; for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) { const cost = a[i - 1] === b[j - 1] ? 0 : 1; dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost); } return dp[a.length][b.length]; }
function translitRu(value) { const map = { а:'a', б:'b', в:'v', г:'g', д:'d', е:'e', ё:'e', ж:'zh', з:'z', и:'i', й:'j', к:'k', л:'l', м:'m', н:'n', о:'o', п:'p', р:'r', с:'s', т:'t', у:'u', ф:'f', х:'h', ц:'c', ч:'ch', ш:'sh', щ:'shch', ъ:'', ы:'y', ь:'', э:'e', ю:'yu', я:'ya' }; return String(value || '').toLowerCase().split('').map(ch => map[ch] ?? ch).join('').normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
function normalizeLatin(value) { return translitRu(value).replace(/[^a-z0-9]/g, ''); }
function formDistance(candidate, form) { return levenshtein(normalizeLatin(candidate), normalizeLatin(form)); }
function isVowel(ch) { return 'aeiouy'.includes(ch); }
function latinToRuCandidates(value) {
  const input = normalizeLatin(value); if (!input) return [];
  const multi = [['sh','ш'], ['ch','ч'], ['zh','ж'], ['ph','ф'], ['th','т'], ['rh','р'], ['ya','я'], ['yu','ю'], ['ts','ц']];
  function build(pos, current, out) {
    if (out.size > 48) return;
    if (pos >= input.length) { out.add(current); return; }
    const rest = input.slice(pos);
    if (rest.startsWith('yo')) { build(pos + 2, current + 'ё', out); build(pos + 2, current + 'е', out); return; }
    const pair = multi.find(([latin]) => rest.startsWith(latin));
    if (pair) { build(pos + pair[0].length, current + pair[1], out); return; }
    const ch = input[pos]; const next = input[pos + 1] || ''; const prev = input[pos - 1] || '';
    const simple = { a:'а', b:'б', d:'д', f:'ф', g:'г', h:'х', i:'и', j:'ж', k:'к', l:'л', m:'м', n:'н', o:'о', p:'п', r:'р', s:'с', t:'т', u:'у', v:'в', z:'з' };
    if (ch === 'c') build(pos + 1, current + ('eiy'.includes(next) ? 'ц' : 'к'), out);
    else if (ch === 'e') { build(pos + 1, current + 'е', out); build(pos + 1, current + 'э', out); }
    else if (ch === 'y') build(pos + 1, current + (isVowel(prev) ? 'й' : 'и'), out);
    else build(pos + 1, current + (simple[ch] ?? ch), out);
  }
  const out = new Set(); build(0, '', out); return [...out];
}
function frequencyFromValue(value) {
  if (typeof value === 'number') return value;
  if (value && typeof value === 'object') {
    const key = ['ipm', 'frequency', 'freq', 'count', 'value'].find(field => Number.isFinite(Number(value[field])));
    return key ? Number(value[key]) : 0;
  }
  return Number.isFinite(Number(value)) ? Number(value) : 0;
}
function pushFrequencyEntry(target, word, frequency = 0) {
  const clean = String(word || '').trim();
  if (!clean || /^\d+$/.test(clean)) return;
  target.push({ word: clean, frequency: Number.isFinite(Number(frequency)) ? Number(frequency) : 0 });
}
function extractFrequencyEntries(json) {
  const entries = [];
  if (Array.isArray(json)) {
    json.forEach(item => {
      if (typeof item === 'string') pushFrequencyEntry(entries, item);
      else if (item && typeof item === 'object') {
        const wordKey = ['word', 'lemma', 'form', 'token', 'vord'].find(key => item[key]);
        pushFrequencyEntry(entries, item[wordKey], frequencyFromValue(item));
      }
    });
  } else if (json && typeof json === 'object') {
    Object.entries(json).forEach(([key, value]) => {
      if (/^\d+$/.test(key) && value && typeof value === 'object' && !Array.isArray(value)) {
        Object.entries(value).forEach(([word, nestedValue]) => pushFrequencyEntry(entries, word, frequencyFromValue(nestedValue)));
      } else {
        pushFrequencyEntry(entries, key, frequencyFromValue(value));
      }
    });
  }
  return entries;
}
function normalizeForLanguage(value, langCode) { return langCode === 'ru' ? String(value || '').toLowerCase().replace(/[^а-яё]/g, '') : normalizeLatin(value); }
function betterEntry(current, next) {
  if (!current) return next;
  if (next.frequency !== current.frequency) return next.frequency > current.frequency ? next : current;
  if (next.word.length !== current.word.length) return next.word.length < current.word.length ? next : current;
  return next.word.localeCompare(current.word) < 0 ? next : current;
}
function buildFrequencyIndex(entries, langCode) {
  const exact = new Map();
  const lengthBuckets = new Map();
  const indexed = [];
  entries.forEach(entry => {
    const word = String(entry.word || '').trim();
    const frequency = Number.isFinite(Number(entry.frequency)) ? Number(entry.frequency) : 0;
    const normalized = normalizeForLanguage(word, langCode);
    const latinNormalized = normalizeLatin(word);
    if (!word || (!normalized && !latinNormalized)) return;
    const item = { word, frequency, normalized, latinNormalized };
    indexed.push(item);
    const length = latinNormalized.length;
    if (length) {
      if (!lengthBuckets.has(length)) lengthBuckets.set(length, []);
      lengthBuckets.get(length).push(item);
    }
    if (normalized) exact.set(normalized, betterEntry(exact.get(normalized), item));
    if (langCode === 'ru' && latinNormalized) exact.set(latinNormalized, betterEntry(exact.get(latinNormalized), item));
  });
  return { entries: indexed, exact, lengthBuckets };
}
async function loadLanguageFrequency(langCode) {
  if (frequencyCache.has(langCode)) return frequencyCache.get(langCode);
  const entries = [];
  for (const { url: source, optional } of FREQUENCY_SOURCES[langCode] || []) {
    const response = await fetch(source);
    if (optional && response.status === 404) continue;
    if (!response.ok) throw new Error(`${langCode}: ${response.status}`);
    extractFrequencyEntries(await response.json()).slice(0, MAX_FREQUENCY_ENTRIES_PER_SOURCE).forEach(item => entries.push({ ...item, source }));
  }
  const index = buildFrequencyIndex(entries, langCode);
  frequencyCache.set(langCode, index);
  return index;
}
function matchDistanceLimit(value) { return normalizeLatin(value).length >= 4 ? 2 : 0; }
function emptyMatch(langCode) { return { language: langCode, form: '', distance: null, source: 'frequency_list', match_type: 'not_found', frequency: 0, passed: false }; }
function betterMatch(current, next) {
  if (!current) return next;
  if (next.match_type !== current.match_type) return next.match_type === 'exact' ? next : current;
  if (next.distance !== current.distance) return next.distance < current.distance ? next : current;
  if (next.frequency !== current.frequency) return next.frequency > current.frequency ? next : current;
  if (next.form.length !== current.form.length) return next.form.length < current.form.length ? next : current;
  return next.form.localeCompare(current.form) < 0 ? next : current;
}
function findBestInternationalismMatch(langCode, interalWord, index) {
  const base = normalizeLatin(interalWord);
  if (!base) return emptyMatch(langCode);
  const searchForms = langCode === 'ru' ? [...new Set([interalWord, ...latinToRuCandidates(interalWord)])] : [interalWord];
  let best = null;
  for (const searchForm of searchForms) {
    const keys = langCode === 'ru' ? [normalizeForLanguage(searchForm, 'ru'), normalizeLatin(searchForm)].filter(Boolean) : [normalizeLatin(searchForm)];
    for (const key of keys) {
      const exact = index.exact.get(key);
      if (exact) best = betterMatch(best, { language: langCode, form: exact.word, distance: formDistance(interalWord, exact.word), source: 'frequency_list', match_type: 'exact', frequency: exact.frequency, passed: true });
    }
  }
  if (best?.match_type === 'exact') return best;
  if (base.length < 4) return best || emptyMatch(langCode);
  for (let length = base.length - 2; length <= base.length + 2; length += 1) {
    for (const entry of index.lengthBuckets.get(length) || []) {
      const distance = levenshtein(base, entry.latinNormalized);
      if (internationalismFormPasses(base, entry.latinNormalized, distance)) best = betterMatch(best, { language: langCode, form: entry.word, distance, source: 'frequency_list', match_type: 'fuzzy', frequency: entry.frequency, passed: true });
    }
  }
  return best || emptyMatch(langCode);
}
async function searchAllLanguages(runId, { onProgress } = {}) {
  const word = state.word.trim();
  const matches = [];
  for (const lang of LANGUAGES) {
    onProgress?.(`${currentLang() === 'en' ? 'Loading' : 'Загрузка'}: ${langName(lang.code)}`);
    const index = await loadLanguageFrequency(lang.code);
    if (!isCurrentRun(runId)) return;
    onProgress?.(`${currentLang() === 'en' ? 'Checking' : 'Проверка'}: ${langName(lang.code)}`);
    matches.push(findBestInternationalismMatch(lang.code, word, index));
  }
  return matches;
}
function effectivePassed(langCode) { if (state.manualOverride[langCode] === true) { const form=state.evidence[langCode];return internationalismFormPasses(normalizeLatin(state.word),normalizeLatin(form),formDistance(state.word,form)); } if (state.manualOverride[langCode] === false) return false; return Boolean(state.autoPassed[langCode]); }
function readEvidence() {
  for (const lang of LANGUAGES) {
    const code = lang.code;
    const old = state.evidence[code] || '';
    const value = byId(`form_${code}`)?.value.trim() || '';
    const pass = byId(`pass_${code}`);
    if (pass) state.manualOverride[code] = pass.indeterminate ? null : Boolean(pass.checked);
    else state.manualOverride[code] = state.manualOverride[code] ?? null;
    state.evidence[code] = value;
    const distance = value ? formDistance(state.word, value) : null;
    if (value !== old) {
      state.autoPassed[code] = internationalismFormPasses(normalizeLatin(state.word), normalizeLatin(value), distance);
      state.matchMeta[code] = { distance, source: 'manual', match_type: value ? 'manual' : 'not_found', frequency: 0 };
    } else if (!value) {
      state.autoPassed[code] = false;
      state.matchMeta[code] = state.matchMeta[code] || { distance: null, source: 'frequency_list', match_type: 'not_found', frequency: 0 };
    }
  }
}
function readState() { state.word = byId('wordInput')?.value.trim() || ''; state.part_of_speech = byId('posInput')?.value || state.part_of_speech; state.semanticConfirmed = byId('semanticConfirmed')?.checked === true; readEvidence(); }
function syncPosSelectOptions() {
  const select = byId('posInput');
  if (!select) return;

  const allowedValues = ['noun', 'adjective', 'verb', 'adverb'];
  const currentValue = allowedValues.includes(state.part_of_speech)
    ? state.part_of_speech
    : allowedValues.includes(select.value)
      ? select.value
      : 'noun';

  select.innerHTML = `
    <option value="noun">${t('noun')}</option>
    <option value="adjective">${t('adjective')}</option>
    <option value="verb">${t('verb')}</option>
    <option value="adverb">${t('adverb')}</option>
  `;

  select.value = currentValue;
  state.part_of_speech = currentValue;

  window.refreshCustomSelect?.(select);
}
async function analyze() {
  readState();
  if (!window.InteralToolForm.requireFields(['wordInput'], currentLang() === 'en' ? 'Enter a word.' : 'Введите слово.')) return;
  const runId = nextRunId();
  state.isSearching = true;
  state.checked = false;
  render();
  window.InteralFormDraft?.save?.();
  window.InteralToolForm.setStatus('busy');
  setButtonStatus('#checkBtn', currentLang() === 'en' ? 'Calculating...' : 'Расчёт...', true, { loading: true });
  try {
    if (!hasFrequencyConfiguration()) throw new Error('Missing frequency-source configuration');
    const matches = await searchAllLanguages(runId, { onProgress: text => setButtonStatus('#checkBtn', text, true, { loading: true }) });
    if (!isCurrentRun(runId)) return;
    for (const match of matches) {
      const code = match.language;
      state.evidence[code] = match.form || '';
      state.autoPassed[code] = Boolean(match.passed);
      state.manualOverride[code] = null;
      state.matchMeta[code] = { distance: match.distance, source: match.source, match_type: match.match_type, frequency: match.frequency || 0 };
    }
    state.checked = true;
    window.InteralToolForm.setStatus('complete');
  } catch (error) {
    if (!isCurrentRun(runId)) return;
    console.error(error);
    const message = error.message === 'Missing frequency-source configuration' ? 'configError' : 'searchError';
    window.InteralToolForm.setStatus('failed', language => I18N[language][message]);
  } finally {
    if (!isCurrentRun(runId)) return;
    state.isSearching = false;
    state.evidenceOpen = true;
    render();
    window.InteralFormDraft?.save?.();
    setButtonStatus('#checkBtn', t('check'), false, { loading: false });
  }
}


function hasUserInputForReset() {
  const hasText = Boolean(byId('wordInput')?.value.trim() || LANGUAGES.some(lang => byId(`form_${lang.code}`)?.value.trim()));
  const hasOverride = LANGUAGES.some(lang => { const pass = byId(`pass_${lang.code}`); return pass && !pass.indeterminate; });
  return hasText || hasOverride || byId('semanticConfirmed')?.checked === true || (byId('posInput')?.value || 'noun') !== 'noun';
}
function clearDomFields() {
  byId('wordInput').value = ''; byId('posInput').value = 'noun'; if (byId('semanticConfirmed')) byId('semanticConfirmed').checked = false;
  LANGUAGES.forEach(lang => { const input = byId(`form_${lang.code}`); if (input) input.value = ''; const pass = byId(`pass_${lang.code}`); if (pass) { pass.checked = false; pass.indeterminate = true; } });
  const output = byId('jsonCardOutput'); if (output) output.value = '';
}
function updateResetButtonVisibility() { const resetBtn = byId('resetBtn'); if (resetBtn) resetBtn.classList.toggle('is-hidden', !hasUserInputForReset()); }
async function resetAll() {
  await window.InteralUI.resetPageState({
    message: t('resetConfirm')
  });
}

function result() { const passed = LANGUAGES.filter(lang => effectivePassed(lang.code)).length; const coverageAccepted = passed >= 5; const semanticConfirmed = state.semanticConfirmed === true; return { passed, total: 6, coverageAccepted, semanticConfirmed, accepted: coverageAccepted && semanticConfirmed }; }
function canCreateCard() {
  return Boolean(state.checked && result().accepted);
}
function setJsonEnabled(enabled) {
  const allowed = enabled === true && canCreateCard();

  const jsonActions = byId('jsonActions');
  const jsonBtn = byId('jsonBtn');
  const generateBtn = byId('generateJsonCardBtn');

  if (jsonActions) jsonActions.hidden = !allowed;

  if (jsonBtn) {
    jsonBtn.hidden = !allowed;
    jsonBtn.disabled = !allowed;
  }

  if (generateBtn) {
    generateBtn.hidden = !allowed;
    generateBtn.disabled = !allowed;
  }
}
function resetSuccessfulCheck() {
  if (window.InteralFormDraft?.isRestoring?.()) return;
  if (state.isSearching) { nextRunId(); window.InteralToolForm.setStatus(); }
  state.isSearching = false;
  state.checked = false;
  state.evidenceOpen = false;
  state.semanticConfirmed = false;
  byId('semanticConfirmed').checked = false;
  state.autoPassed = emptyLangMap(false);
  state.matchMeta = emptyLangMap(null);
  setJsonEnabled(false);
  const evidenceSection = byId('evidenceSection');
  if (evidenceSection) evidenceSection.hidden = true;
  const resultSection = byId('resultSection');
  if (resultSection) resultSection.hidden = true;
  window.InteralFormDraft?.save?.();
}
function getAuthorBlock() { if (!byId('useAuthorBlock')?.checked) return null; const displayName = byId('authorDisplayName')?.value.trim() || ''; const contactType = byId('authorContactType')?.value || 'telegram'; const contactValue = byId('authorContactValue')?.value.trim() || ''; const author = {}; if (displayName) author.display_name = displayName; if (contactValue) author.contacts = [{ type: contactType, url: window.InteralJsonCardModal?.normalizeContact?.(contactType, contactValue) || contactValue }]; return Object.keys(author).length ? author : null; }
function evidenceForCard(lang) { const code = lang.code; const form = state.evidence[code] || ''; const meta = state.matchMeta[code] || {}; const evidence = { language: code, form, distance: Number.isFinite(Number(meta.distance)) ? Number(meta.distance) : null, passed: effectivePassed(code) }; if (meta.source && meta.source !== 'frequency_list') evidence.source = meta.source; return evidence; }
function makeCardDraft() { const r = result(); const card = { version: '1.0', methodology_version: METHODOLOGY_VERSION, card_type: 'vord_card', vord_type: 'in', interal: { word: byId('wordInput')?.value.trim() || state.word, part_of_speech: byId('posInput')?.value || state.part_of_speech }, procedure: 'internationalism', coverage: { passed: r.passed, total: 6 }, semantic_correspondence_confirmed: r.semanticConfirmed, language_evidence: LANGUAGES.map(evidenceForCard) }; const author = getAuthorBlock(); if (author) card.author = author; return card; }
function makeCard() { return makeCardDraft(); }
function generateJson() { if (canCreateCard()) openJsonModal(); }
function renderEvidenceRows() {
  return LANGUAGES.map(lang => {
    const code = lang.code;
    const form = state.evidence[code] || '';
    const passed = effectivePassed(code);
    const override = state.manualOverride[code];
    const name = langName(code);
    return `<article class="language-card"><div class="language-card__top"><span class="language-code">${escapeHtml(name)}</span><span class="status-mark ${passed ? 'ok' : 'bad'}">${passed ? '✓' : '×'}</span></div><label class="sr-only" for="form_${code}">${escapeHtml(name)}</label><input class="interal-input" id="form_${code}" value="${escapeHtml(form)}" placeholder="—"><label class="language-card__check"><input id="pass_${code}" type="checkbox" aria-label="${escapeHtml(t('table.passed'))}" data-override="${override === null || override === undefined ? 'auto' : 'manual'}" ${passed ? 'checked' : ''}></label></article>`;
  }).join('');
}
function renderResult() {
  const r = result();
  const checked = Boolean(state.checked);
  const accepted = checked && r.accepted;
  byId('resultBox').innerHTML = `<span class="status-pill ${r.accepted ? 'ok' : 'bad'}">${r.accepted ? t('accept') : t('reject')}</span><dl><div><dt>${t('coverage')}</dt><dd>${r.passed}/${r.total}</dd></div><div><dt>${t('required')}</dt><dd>5/6</dd></div><div><dt>${t('semanticConfirmed')}</dt><dd>${r.semanticConfirmed ? '✓' : '×'}</dd></div></dl>${r.semanticConfirmed ? '' : `<p class="muted">${escapeHtml(t('semanticRequired'))}</p>`}`;
  const evidenceSection = byId('evidenceSection');
  if (evidenceSection) evidenceSection.hidden = state.isSearching || !state.evidenceOpen;
  const resultSection = byId('resultSection');
  if (resultSection) resultSection.hidden = !checked;
  setJsonEnabled(accepted);
}
function updateManualEvidence(target) {
  if (window.InteralFormDraft?.isRestoring?.()) return;
  readEvidence();
  state.checked = false;
  state.semanticConfirmed = false;
  byId('semanticConfirmed').checked = false;

  const code = target.id.slice(5);
  const mark = target.closest('.language-card').querySelector('.status-mark');
  const passed = effectivePassed(code);
  mark.textContent = passed ? '✓' : '×';
  mark.classList.toggle('ok', passed);
  mark.classList.toggle('bad', !passed);
  byId(`pass_${code}`).dataset.override = state.manualOverride[code] == null ? 'auto' : 'manual';
  renderResult();
  updateResetButtonVisibility();
  window.InteralFormDraft?.save?.();
}

function render() {
  renderChrome(); document.title = t('title'); byId('pageTitle').textContent = t('title'); byId('pageLead').textContent = t('lead');
  byId('paramsTitle').textContent = t('params'); byId('wordLabel').textContent = t('word'); byId('posLabel').textContent = t('pos'); byId('semanticConfirmedLabel').textContent = t('semanticConfirmed'); setButtonStatus('#checkBtn', state.isSearching ? (currentLang() === 'en' ? 'Searching...' : 'Поиск...') : t('check'), state.isSearching, { loading: state.isSearching }); byId('evidenceTitle').textContent = t('evidence'); byId('decisionTitle').textContent = t('decision'); byId('jsonBtn').textContent = t('json'); byId('resetBtn').title = t('resetAria'); byId('resetBtn').setAttribute('aria-label', t('resetAria'));
  const posInput = byId('posInput');
  if (posInput && posInput.value !== state.part_of_speech) {
    posInput.value = state.part_of_speech || 'noun';
    window.refreshCustomSelect?.(posInput);
  }
  byId('evidenceBox').innerHTML = `<div class="language-grid">${renderEvidenceRows()}</div>`; LANGUAGES.forEach(lang => { const pass = byId(`pass_${lang.code}`); if (pass && (state.manualOverride[lang.code] === null || state.manualOverride[lang.code] === undefined)) pass.indeterminate = true; });
  renderResult(); updateResetButtonVisibility();
}

function collectInternationalismesPageState() {
  const r = result();
  return { version: 2, methodology_version: METHODOLOGY_VERSION, page: location.pathname, fields: { word: state.word, partOfSpeech: state.part_of_speech, semanticConfirmed: state.semanticConfirmed === true, languageForms: { ...state.evidence }, manualOverrides: { ...state.manualOverride } }, result: state.checked ? { passed: r.passed, total: r.total, accepted: r.accepted, languageEvidence: LANGUAGES.map((lang) => ({ code: lang.code, form: state.evidence[lang.code] || '', passed: effectivePassed(lang.code), meta: state.matchMeta[lang.code] || null })) } : null, flags: { checked: Boolean(state.checked), accepted: Boolean(state.checked && r.accepted) }, ui: { activeTab: null, selectedLanguage: null, evidenceOpen: state.evidenceOpen }, savedAt: new Date().toISOString() };
}
function importInternationalismesPageState(saved = {}) {
  const source = saved.version === 2 && saved.fields ? saved : { fields: { word: saved.word, partOfSpeech: saved.part_of_speech || saved.partOfSpeech, languageForms: saved.evidence || saved.languageForms, manualOverrides: saved.manualOverride || saved.manualOverrides }, result: saved.result, flags: { checked: saved.checked, accepted: saved.accepted } };
  const fields = source.fields || {};
  state.word = fields.word || '';
  state.part_of_speech = fields.partOfSpeech || 'noun';
  state.semanticConfirmed = fields.semanticConfirmed === true;
  state.evidence = { ...emptyLangMap(''), ...(fields.languageForms || {}) };
  state.manualOverride = { ...emptyLangMap(null), ...(fields.manualOverrides || {}) };
  state.autoPassed = emptyLangMap(false);
  state.matchMeta = emptyLangMap(null);
  (source.result?.languageEvidence || []).forEach((row) => { if (row?.code) { state.autoPassed[row.code] = Boolean(row.passed); state.matchMeta[row.code] = row.meta || null; if (row.form != null) state.evidence[row.code] = row.form; } });
  for (const lang of LANGUAGES) { const code=lang.code,form=state.evidence[code]; const distance=form?formDistance(state.word,form):null;state.autoPassed[code]=internationalismFormPasses(normalizeLatin(state.word),normalizeLatin(form),distance); }
  if (saved.methodology_version !== METHODOLOGY_VERSION) state.manualOverride=emptyLangMap(null);
  state.checked = Boolean(source.flags?.checked || source.result);
  state.evidenceOpen = state.checked || source.ui?.evidenceOpen === true;
  byId('wordInput').value = state.word; byId('posInput').value = state.part_of_speech; if (byId('semanticConfirmed')) byId('semanticConfirmed').checked = state.semanticConfirmed;
  render(); setJsonEnabled(Boolean(source.flags?.accepted));
  updateResetButtonVisibility();
  return true;
}
window.InteralPageStateExport = collectInternationalismesPageState;
window.InteralPageStateImport = importInternationalismesPageState;

const jsonFilename = 'internationalism-card.json';
function bindJsonModal() {
  if (!window.InteralJsonCardModal) throw new Error(t('jsonModuleUnavailable')); if (!window.InteralJsonCards) throw new Error(t('jsonModuleUnavailable')); window.InteralJsonCardModal.init({ getLanguage: currentLang, getTexts: () => t('jsonCard'), buildCard: async ({ onProgress } = {}) => { readState(); if (!canCreateCard()) throw new Error(t('jsonCard.unavailable')); onProgress?.(t('buildingCard')); return makeCard(); }, createCardOnServer: (card, ctx) => window.InteralJsonCards.createCardOnServer(card, { section: 'internationalismes', title: card?.interal?.word, category: 'in', onProgress: ctx?.onProgress }), formatCard: (card) => JSON.stringify(card, null, 2), getFilename: () => jsonFilename });
  document.addEventListener('interal:languagechange', () => { document.documentElement.lang = currentLang(); readState(); syncPosSelectOptions(); render(); });
  byId('resetBtn')?.addEventListener('click', resetAll);
  byId('checkBtn')?.addEventListener('click', analyze);
  byId('app')?.addEventListener('input', event => {
    const target = event.target;
    if (target?.id === 'wordInput') {
      state.word = target.value;
      if (!window.InteralFormDraft?.isRestoring?.()) {
        state.evidence = emptyLangMap('');
        state.manualOverride = emptyLangMap(null);
      }
      resetSuccessfulCheck();
      render();
      return;
    }
    if (target?.id === 'posInput') return;
    if (target?.id?.startsWith('form_')) { updateManualEvidence(target); return; }
    updateResetButtonVisibility();
  });
  byId('app')?.addEventListener('change', event => {
    const target = event.target;
    if (target?.id?.startsWith('pass_')) { updateManualEvidence(target); return; }
    if (target?.id?.startsWith('form_')) return;
    if (target?.id === 'semanticConfirmed') { state.semanticConfirmed = target.checked === true; render(); window.InteralFormDraft?.save?.(); return; }
    if (target?.id === 'posInput') { state.part_of_speech = target.value || 'noun'; resetSuccessfulCheck(); updateResetButtonVisibility(); window.refreshCustomSelect?.(target); window.InteralFormDraft?.save?.(); return; }
    readState(); render();
  });
}
document.documentElement.lang = currentLang();
try { bindJsonModal(); } catch (error) { console.error('Could not initialize JSON card module:', error); alert(currentLang() === 'en' ? 'Could not load the JSON card module. Reload the page.' : 'Не удалось загрузить модуль JSON-карточек. Обновите страницу.'); }
syncPosSelectOptions();
render();
