const API_BASE = location.hostname === 'landquart.github.io' ? 'https://interal.vercel.app' : '';
const MORPHEME_TYPES = ['suffix', 'prefix'];
const CARD_SECTION = 'affixes';
const AFFIX_PROCEDURES = ['international_affix', 'associativ_affix', 'alter_affix'];
const CONTROL_LANGUAGES = ['en', 'de', 'fr', 'es', 'it', 'ru'];
const AUXILIARY_LANGUAGES = ['pl', 'sv', 'ca', 'oc', 'ro'];
const AFFIXES_SHARE_PATH = '/interal/affixes/';
const AFFIXES_STORAGE_KEYS = ['affixes-state-v1', 'interal_affixes_state'];
const hadShortShareParamOnLoad = new URLSearchParams(location.search).has('s');

const UI_TEXT = {
  ru: {
    pageTitle: 'Аффиксы', formLabel: 'Аффикс', meaningLabel: 'Значение', typeLabel: 'Тип аффикса', commentLabel: 'Комментарий (необязательно)', suffix: 'Суффикс', prefix: 'Префикс', check: 'Проверить', checking: 'Проверка…', affixPlaceholder: 'Например: -ion, re-, -ilo', meaningPlaceholder: 'Например: действие, результат действия', close: 'Закрыть', required: 'Введите аффикс и значение.', apiError: 'Не удалось проверить аффикс.', reset: 'Сбросить', resetConfirm: 'Сбросить введённые данные? Это действие нельзя отменить.', restoreSuccess: 'Данные восстановлены из ссылки.', restoreError: 'Не удалось восстановить данные из ссылки.',
    decisionTitle: 'Решение', eligible: 'Аффикс соответствует критериям. Можно сформировать JSON-карточку.', rejected: 'Аффикс не соответствует критериям. JSON-карточку сформировать нельзя.', review: 'Требуется ручная проверка. JSON-карточку пока нельзя сформировать.', recommendedForm: 'Рекомендуемая форма', procedure: 'Процедура', procedureNames: { international_affix: 'Международные аффиксы', associativ_affix: 'Ассоциативные аффиксы', alter_affix: 'Иные аффиксы' }, controlLanguages: 'Контрольные языки', auxiliaryLanguages: 'Вспомогательные языки', createJson: 'Сформировать JSON-карточку', creatingJson: 'Формирование…', cardBlocked: 'JSON-карточку можно сформировать только после положительной проверки.', jsonTitle: 'JSON-карточка', copyJson: 'Скопировать JSON-карточку', copiedJson: 'JSON-карточка скопирована.', downloadJson: 'Скачать JSON-карточку', jsonError: 'Не удалось сформировать JSON-карточку.', completed: 'Карточка сформирована', jsonModuleUnavailable: 'Модуль создания JSON-карточек не загружен. Перезагрузите страницу.', checkingAffix: 'Qwen: проверка аффикса...', processingResult: 'Обработка результата...', done: 'Готово', error: 'Ошибка'
  },
  en: {
    pageTitle: 'Affixes', formLabel: 'Affix', meaningLabel: 'Meaning', typeLabel: 'Affix type', commentLabel: 'Comment (optional)', suffix: 'Suffix', prefix: 'Prefix', check: 'Check', checking: 'Checking…', affixPlaceholder: 'For example: -ion, re-, -ilo', meaningPlaceholder: 'For example: action, result of an action', close: 'Close', required: 'Enter an affix and a meaning.', apiError: 'Could not check the affix.', reset: 'Reset', resetConfirm: 'Reset entered data? This action cannot be undone.', restoreSuccess: 'Data restored from link.', restoreError: 'Could not restore data from link.',
    decisionTitle: 'Decision', eligible: 'The affix meets the criteria. A JSON card can be created.', rejected: 'The affix does not meet the criteria. A JSON card cannot be created.', review: 'Manual review is required. A JSON card cannot be created yet.', recommendedForm: 'Recommended form', procedure: 'Procedure', procedureNames: { international_affix: 'International affixes', associativ_affix: 'Associative affixes', alter_affix: 'Other affixes' }, controlLanguages: 'Control languages', auxiliaryLanguages: 'Auxiliary languages', createJson: 'Create JSON card', creatingJson: 'Creating…', cardBlocked: 'A JSON card can be created only after a positive check.', jsonTitle: 'JSON card', copyJson: 'Copy JSON card', copiedJson: 'JSON card copied.', downloadJson: 'Download JSON card', jsonError: 'Could not create JSON card.', completed: 'Card created', jsonModuleUnavailable: 'The JSON card module is unavailable. Reload the page.', checkingAffix: 'Qwen: checking affix...', processingResult: 'Processing result...', done: 'Done', error: 'Error'
  }
};

const $ = (id) => document.getElementById(id);
function currentLang() { return localStorage.getItem('interal.lang') === 'en' ? 'en' : 'ru'; }
const lang = () => currentLang();
const t = () => UI_TEXT[lang()];
let lastAnalysis = null;
let lastCard = null;
function setButtonStatus(selector, text, disabled = true, options = {}) { return window.InteralButtonStatus?.setButtonStatus(selector, text, disabled, options) ?? false; }

function escapeHtml(value) { return String(value ?? '').replace(/[&<>'"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[ch])); }
function isObject(value) { return value && typeof value === 'object' && !Array.isArray(value); }
function canCreateCard(result) { return result?.eligible === true && result?.decision?.status === 'accepted' && result?.decision?.accepted === true && result?.decision?.needs_manual_review === false; }
function statusText(result) { if (canCreateCard(result)) return ['ok', t().eligible]; if (result?.decision?.status === 'needs_manual_review') return ['review', t().review]; return ['bad', t().rejected]; }

function showNotice(message, type = 'error') { const box = $('noticeBox'); box.textContent = message; box.className = `notice-box ${type}`; box.hidden = false; clearTimeout(showNotice._timer); showNotice._timer = setTimeout(() => { box.hidden = true; }, 3600); }
function setJsonEnabled(enabled) { $('jsonActions').hidden = !enabled; $('jsonBtn').hidden = !enabled; $('jsonBtn').disabled = !enabled; }

function applyI18n() {
  const u = t();
  document.title = `${u.pageTitle} — Interal`;
  $('pageTitle').textContent = u.pageTitle; $('formLabel').textContent = u.formLabel; $('meaningLabel').textContent = u.meaningLabel; $('typeLabel').textContent = u.typeLabel; $('commentLabel').textContent = u.commentLabel; setButtonStatus('#checkButton', u.check, false); $('decisionTitle').textContent = u.decisionTitle; $('jsonBtn').textContent = u.createJson;
  $('formInput').placeholder = u.affixPlaceholder; $('meaningInput').placeholder = u.meaningPlaceholder; $('commentInput').removeAttribute('placeholder');
  const current = $('morphemeTypeInput').value || 'suffix'; $('morphemeTypeInput').innerHTML = MORPHEME_TYPES.map((value) => `<option value="${value}">${u[value]}</option>`).join(''); $('morphemeTypeInput').value = MORPHEME_TYPES.includes(current) ? current : 'suffix'; window.refreshCustomSelect?.($('morphemeTypeInput'));
  window.affixesJsonModal?.applyTexts?.(); $('resetBtn')?.setAttribute('aria-label', u.reset); $('resetBtn')?.setAttribute('title', u.reset);
  if (lastAnalysis) renderAnalysis(lastAnalysis);
}

function sanitizeLastCard(card) { if (!isObject(card) || card.card_type !== 'affix_card') return null; const allowedKeys = ['id', 'status', 'form', 'morpheme_type', 'procedure', 'version', 'card_type', 'vord_type', 'created_at', 'meaning', 'criteria', 'calculation', 'evidence', 'forms', 'decision']; return allowedKeys.reduce((result, key) => { if (Object.prototype.hasOwnProperty.call(card, key)) result[key] = card[key]; return result; }, {}); }
function sanitizeAnalysis(analysis) { if (!isObject(analysis)) return null; return analysis; }
function collectShareFields() { return { formInput: $('formInput').value, meaningInput: $('meaningInput').value, morphemeTypeInput: $('morphemeTypeInput').value, commentInput: $('commentInput').value }; }
function compactAffixAnalysis(value) { return sanitizeAnalysis(value); }
function collectAffixesState() { const analysis = compactAffixAnalysis(lastAnalysis); return { version: 2, page: location.pathname, fields: { form: $('formInput').value.trim(), meaning: $('meaningInput').value.trim(), morphemeType: $('morphemeTypeInput').value, comment: $('commentInput').value.trim() }, result: analysis, flags: { checked: Boolean(analysis), accepted: canCreateCard(analysis) }, savedCard: lastCard ? { id:lastCard.id, status:lastCard.status } : null, savedAt: new Date().toISOString(), form: $('formInput').value.trim(), meaningInput: $('meaningInput').value.trim(), morphemeType: $('morphemeTypeInput').value, comment: $('commentInput').value.trim(), lastAnalysis: analysis, lastCard: sanitizeLastCard(lastCard) }; }
function saveAffixesDraft() { window.InteralFormDraft?.save?.(); }
function hasResettableState() { return Boolean($('formInput').value.trim() || $('meaningInput').value.trim() || $('commentInput').value.trim() || $('morphemeTypeInput').value === 'prefix' || lastAnalysis || lastCard); }
function updateStateControls() { $('resetBtn')?.classList.toggle('is-hidden', !hasResettableState()); }
function applyAffixesState(state = {}) { if (!isObject(state)) return false; const fields = state.version === 2 && state.fields ? state.fields : state; const storedAnalysis = state.version === 2 ? state.result : state.lastAnalysis; const analysis = storedAnalysis?.procedure === 'associativ_affix' && storedAnalysis?.calculation?.methodology_version !== '2026-09-09' ? null : storedAnalysis; $('formInput').value = fields.form ?? fields.formInput ?? ''; $('meaningInput').value = fields.meaning ?? fields.meaningInput ?? ''; $('morphemeTypeInput').value = MORPHEME_TYPES.includes(fields.morphemeType || fields.morphemeTypeInput) ? (fields.morphemeType || fields.morphemeTypeInput) : 'suffix'; $('commentInput').value = fields.comment ?? fields.commentInput ?? ''; lastCard = sanitizeLastCard(state.lastCard); if (lastCard) $('jsonCardOutput').value = JSON.stringify(lastCard, null, 2); if (analysis) renderAnalysis(analysis); else { lastAnalysis = null; $('resultSection').hidden = true; $('resultBox').innerHTML = ''; setJsonEnabled(false); } updateStateControls(); return true; }
function invalidateAffixesResult() { if (window.InteralFormDraft?.isRestoring?.()) return; lastAnalysis = null; lastCard = null; $('jsonCardOutput').value = ''; $('resultSection').hidden = true; $('resultBox').innerHTML = ''; setJsonEnabled(false); saveAffixesDraft(); updateStateControls(); }
window.InteralPageStateExport = collectAffixesState;
window.InteralPageStateImport = applyAffixesState;

function collectPayload() { return { form: $('formInput').value.trim(), meaningInput: $('meaningInput').value.trim(), morphemeType: $('morphemeTypeInput').value, comment: $('commentInput').value.trim() }; }
function validatePayload(payload) { if (!payload.form || !payload.meaningInput || !MORPHEME_TYPES.includes(payload.morphemeType)) throw new Error(t().required); }
function validAffixCard(card) { return isObject(card) && card.form && MORPHEME_TYPES.includes(card.morphemeType) && AFFIX_PROCEDURES.includes(card.procedure) && isObject(card.meaning) && isObject(card.criteria) && isObject(card.forms); }
function normalizeAnalysis(data, payload) { const source = isObject(data?.analysis) ? data.analysis : (isObject(data?.result) ? data.result : null); if (source) return { ...source, recommendedForm: source.recommendedForm || source.form || payload.form, morphemeType: MORPHEME_TYPES.includes(source.morphemeType) ? source.morphemeType : payload.morphemeType };
  const card = data?.card; const accepted = validAffixCard(card); return { eligible: accepted, decision: { status: accepted ? 'accepted' : 'needs_manual_review', accepted, rejected: false, needs_manual_review: !accepted }, recommendedForm: card?.form || payload.form, form: card?.form || payload.form, morphemeType: MORPHEME_TYPES.includes(card?.morphemeType) ? card.morphemeType : payload.morphemeType, procedure: AFFIX_PROCEDURES.includes(card?.procedure) ? card.procedure : '', meaning: isObject(card?.meaning) ? card.meaning : {}, criteria: isObject(card?.criteria) ? card.criteria : {}, calculation: isObject(card?.calculation) ? card.calculation : null, evidence: isObject(card?.evidence) ? card.evidence : {}, forms: isObject(card?.forms) ? card.forms : {}, shortConclusion: accepted ? t().eligible : t().review };
}
async function verifyAssociativeAffixCalculation(result) {
  if (result?.procedure !== 'associativ_affix') return result;
  const [{ getFrequencyProfile }, { calculateAssociativeAffix }] = await Promise.all([
    import('../associativvordes/js/frequency-loader.js'),
    import('../shared/associative-affix-calculation.mjs')
  ]);
  const basePath = location.hostname === 'landquart.github.io'
    ? '/interal/associativvordes/frequency lists'
    : '/associativvordes/frequency lists';
  const proposed = result?.evidence?.frequencyWords || {};
  const verified = {};
  for (const code of CONTROL_LANGUAGES) {
    const words = Array.isArray(proposed?.[code]) ? proposed[code] : [];
    verified[code] = [];
    for (const source of words) {
      const word = String(typeof source === 'string' ? source : (source?.word || source?.lemma || source?.form || '')).trim();
      if (!word) continue;
      const profile = await getFrequencyProfile(code, word, { basePath });
      verified[code].push({
        ...(isObject(source) ? source : {}),
        word,
        ipm: profile.combined_ipm,
        frequency_score: profile.frequency_score,
        category_breakdown: profile.category_breakdown,
        frequency_warnings: profile.warnings
      });
    }
  }
  const calculation = calculateAssociativeAffix(verified);
  calculation.review_required ||= typeof result.criteria?.meaningClear !== 'boolean';
  calculation.accepted &&= result.criteria?.meaningClear === true && !calculation.review_required;
  const decision = { status: calculation.accepted ? 'accepted' : (calculation.review_required ? 'needs_manual_review' : 'rejected'), accepted: calculation.accepted, rejected: !calculation.accepted && !calculation.review_required, needs_manual_review: calculation.review_required };
  return {
    ...result,
    eligible: calculation.accepted,
    decision,
    criteria: { ...result.criteria, ...calculation.criteria, ipm_threshold: 3, FAa_threshold: calculation.threshold },
    calculation,
    evidence: { ...(result.evidence || {}), frequencyWords: calculation.normalizedFrequencyWords }
  };
}
function langRows(codes, values = {}) { return `<div class="language-table-wrap"><table><tbody>${codes.map(code => `<tr><th>${escapeHtml(code.toUpperCase())}</th><td>${escapeHtml((Array.isArray(values?.[code]) ? values[code].join(', ') : values?.[code]) || '—')}</td></tr>`).join('')}</tbody></table></div>`; }
function renderObjectList(object) { if (!isObject(object)) return '<li>—</li>'; const entries = Object.entries(object); if (!entries.length) return '<li>—</li>'; return entries.map(([key, value]) => `<li><b>${escapeHtml(key)}:</b> ${escapeHtml(isObject(value) ? JSON.stringify(value) : value)}</li>`).join(''); }
function procedureDisplayName(procedure) { return t().procedureNames?.[procedure] || procedure || '—'; }
function renderAssociativeAffixCalculation(result) {
  if (result?.procedure !== 'associativ_affix' || !isObject(result?.calculation)) return '';
  const c = result.calculation;
  const u = lang() === 'en' ? {
    title: 'FA<sub>a</sub> details', language: 'Language', speakers: 'Speakers N', words: 'Selected words', totalIpm: 'Total IPM', average: 'Frequency F<sub>l</sub>', weighted: 'N<sub>l</sub> × F<sub>l</sub>', weightedTotal: 'Weighted score total', speakersTotal: 'Speakers total', result: 'FA<sub>a</sub>', criteria: 'Acceptance criteria', met: 'met', notMet: 'not met'
  } : {
    title: 'Детализация FA<sub>a</sub>', language: 'Язык', speakers: 'Число говорящих N', words: 'Выбрано слов', totalIpm: 'Сумма IPM', average: 'Частотный F<sub>l</sub>', weighted: 'N<sub>l</sub> × F<sub>l</sub>', weightedTotal: 'Сумма взвешенных результатов', speakersTotal: 'Сумма N представленных языков', result: 'FA<sub>a</sub>', criteria: 'Критерии принятия', met: 'выполнено', notMet: 'не выполнено'
  };
  const number = new Intl.NumberFormat(lang() === 'en' ? 'en' : 'ru', { maximumFractionDigits: 2 });
  const criterion = (name, passed) => `<li><strong>${escapeHtml(name)}:</strong> ${passed ? u.met : u.notMet}</li>`;
  return `<details open><summary>${u.title}</summary><div class="language-table-wrap"><table><thead><tr><th>${u.language}</th><th>${u.speakers}</th><th>${u.words}</th><th>${u.totalIpm}</th><th>${u.average}</th><th>${u.weighted}</th></tr></thead><tbody>${(c.languageDetails || []).map(item => `<tr><th>${escapeHtml(item.language.toUpperCase())}</th><td>${number.format(item.speakers)}</td><td>${item.selectedCount}</td><td>${number.format(item.totalIpm)}</td><td>${number.format(item.averageF)}</td><td>${number.format(item.weightedScore)}</td></tr>`).join('')}</tbody></table></div><ul><li><strong>${u.weightedTotal}:</strong> ${number.format(c.weightedScoreTotal)}</li><li><strong>${u.speakersTotal}:</strong> ${number.format(c.speakersTotal)}</li><li><strong>${u.result}:</strong> ${number.format(c.FAa)} %</li></ul></details><details open><summary>${u.criteria}</summary><ul>${Object.entries(c.criteria || {}).map(([name, passed]) => criterion(name, passed === true)).join('')}</ul></details>`;
}
function renderAnalysis(result) {
  lastAnalysis = result;
  $('resultSection').hidden = false;
  const [cls, message] = statusText(result);
  const form = result?.recommendedForm || result?.form || $('formInput').value.trim() || '—';
  const procedure = procedureDisplayName(result?.procedure);
  $('resultBox').innerHTML = `<div class="decision-card"><div class="status ${cls}">${escapeHtml(message)}</div><div class="decision-main"><div class="decision-main-item"><span class="decision-label">${escapeHtml(t().recommendedForm)}</span><strong class="decision-form">${escapeHtml(form)}</strong></div><div class="decision-main-item"><span class="decision-label">${escapeHtml(t().procedure)}</span><strong>${escapeHtml(procedure)}</strong></div></div>${renderAssociativeAffixCalculation(result)}<details open><summary>${escapeHtml(t().controlLanguages)}</summary>${langRows(CONTROL_LANGUAGES, result?.forms?.controlLanguages || result?.evidence?.controlLanguages)}</details><details open><summary>${escapeHtml(t().auxiliaryLanguages)}</summary>${langRows(AUXILIARY_LANGUAGES, result?.forms?.auxiliaryLanguages)}</details><details open><summary>${lang()==='en'?'Passed criteria':'Пройденные критерии'}</summary><ul>${renderObjectList(result?.criteria)}</ul></details><details><summary>${lang()==='en'?'Risks':'Риски'}</summary><ul>${(Array.isArray(result?.risks)&&result.risks.length?result.risks:['—']).map(x=>`<li>${escapeHtml(x)}</li>`).join('')}</ul></details></div>`;
  setJsonEnabled(canCreateCard(result));
}

async function checkAffix(event) { event.preventDefault(); const payload = collectPayload(); saveAffixesDraft(); const english = currentLang() === 'en';
    if (!window.InteralToolForm.requireFields(['formInput','meaningInput','morphemeTypeInput'], {
      formInput: english ? 'Enter an affix.' : 'Введите аффикс.',
      meaningInput: english ? 'Enter the meaning.' : 'Введите значение.',
      morphemeTypeInput: english ? 'Choose the affix type.' : 'Выберите тип аффикса.',
    })) return; try { validatePayload(payload); } catch (error) { showNotice(error.message, 'error'); return; } invalidateAffixesResult(); saveAffixesDraft(); $('noticeBox').hidden = true; window.InteralToolForm.setStatus('busy'); setButtonStatus('#checkButton', t().checking, true, { loading: true }); try { setButtonStatus('#checkButton', t().checkingAffix, true, { loading: true }); const response = await fetch(`${API_BASE}/api/qwen-analyze`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ task: 'affixes_check', payload, interfaceLanguage: lang() }) }); setButtonStatus('#checkButton', t().processingResult, true, { loading: true }); const data = await response.json().catch(() => null); if (!response.ok || (!data?.ok && !data?.card && !data?.analysis)) throw new Error(data?.error || t().apiError); const analysis = await verifyAssociativeAffixCalculation(normalizeAnalysis(data, payload));
    if (JSON.stringify(collectPayload()) !== JSON.stringify(payload)) { window.InteralToolForm.setStatus(); return; }
    lastAnalysis = analysis; lastCard = null; $('jsonCardOutput').value = ''; renderAnalysis(lastAnalysis); saveAffixesDraft(); updateStateControls(); window.InteralToolForm.setStatus('complete'); setButtonStatus('#checkButton', t().done, true, { loading: true }); } catch (error) { console.error(error); window.InteralToolForm.setStatus('failed', error?.code === 'MISSING_LANGUAGE_SPEAKERS'
      ? language => language === 'en'
        ? 'Speaker data for the affix calculation is unavailable. Try again.'
        : 'Не удалось получить данные о числе говорящих для расчёта. Попробуйте ещё раз.'
      : undefined); setButtonStatus('#checkButton', t().error, false, { loading: false }); return; } finally { setButtonStatus('#checkButton', t().check, false, { loading: false }); } }
function buildAffixCard(author = null) { if (!canCreateCard(lastAnalysis)) throw new Error(t().cardBlocked); const card = { version: '1.0', card_type: 'affix_card', vord_type: 'af', form: lastAnalysis.recommendedForm || lastAnalysis.form || $('formInput').value.trim(), morpheme_type: MORPHEME_TYPES.includes(lastAnalysis.morphemeType) ? lastAnalysis.morphemeType : $('morphemeTypeInput').value, meaning: isObject(lastAnalysis.meaning) ? lastAnalysis.meaning : {}, procedure: AFFIX_PROCEDURES.includes(lastAnalysis.procedure) ? lastAnalysis.procedure : 'alter_affix', criteria: isObject(lastAnalysis.criteria) ? lastAnalysis.criteria : {}, ...(isObject(lastAnalysis.calculation) ? { calculation: lastAnalysis.calculation } : {}), ...(isObject(lastAnalysis.evidence) ? { evidence: lastAnalysis.evidence } : {}), forms: isObject(lastAnalysis.forms) ? lastAnalysis.forms : { controlLanguages: {}, auxiliaryLanguages: {} } }; if (isObject(lastAnalysis.decision) && lastAnalysis.decision.status) card.decision = { status: lastAnalysis.decision.status, accepted: lastAnalysis.decision.accepted === true }; if (author) card.author = author; return card; }
async function createJsonCard({ author, onProgress } = {}) { onProgress?.(lang() === 'en' ? 'Building card...' : 'Сборка карточки...'); return buildAffixCard(author); }
function getJsonCardTexts() { return { close: t().close, title: t().jsonTitle, useAuthor: lang() === 'en' ? 'Add authorship' : 'Указать авторство', authorName: lang() === 'en' ? 'Name or nickname' : 'Имя или ник', contactType: lang() === 'en' ? 'Contact type' : 'Тип контакта', contact: lang() === 'en' ? 'Contact' : 'Контакт', rememberAuthor: lang() === 'en' ? 'Remember for future cards' : 'Запомнить для следующих карточек', clearSavedAuthor: lang() === 'en' ? 'Delete saved data' : 'Удалить сохранённые данные', generate: lang() === 'en' ? 'Generate card' : 'Сгенерировать карточку', generating: lang() === 'en' ? 'Generating...' : 'Генерация...', output: lang() === 'en' ? 'Generated JSON' : 'Готовый JSON', copy: t().copyJson, copied: t().copiedJson, copiedTitle: lang() === 'en' ? 'Copied' : 'Скопировано', download: t().downloadJson, empty: lang() === 'en' ? 'Generate the JSON card first.' : 'Сначала сгенерируйте JSON-карточку.', unavailable: lang() === 'en' ? 'The JSON card is available only after a successful check.' : 'JSON-карточка доступна только после успешной проверки.' }; }
function resetLocalState() { $('formInput').value = ''; $('meaningInput').value = ''; $('morphemeTypeInput').value = 'suffix'; $('commentInput').value = ''; $('resultSection').hidden = true; $('resultBox').innerHTML = ''; setJsonEnabled(false); lastAnalysis = null; lastCard = null; $('jsonCardOutput').value = ''; closeModal(); try { AFFIXES_STORAGE_KEYS.forEach((key) => localStorage.removeItem(key)); } catch {} updateStateControls(); }

document.addEventListener('DOMContentLoaded', () => { document.documentElement.lang = currentLang();
  applyI18n(); setJsonEnabled(false); updateStateControls();
  $('affixForm').addEventListener('submit', checkAffix); try { if (!window.InteralJsonCardModal) throw new Error(t().jsonModuleUnavailable); if (!window.InteralJsonCards) throw new Error(t().jsonModuleUnavailable); window.affixesJsonModal = window.InteralJsonCardModal.init({ getLanguage: lang, getTexts: getJsonCardTexts, buildCard: ({ author, onProgress } = {}) => createJsonCard({ author, onProgress }), createCardOnServer: (card, ctx) => window.InteralJsonCards.createCardOnServer(card, { section: CARD_SECTION, title: card.form, category: 'af', endpoint: `${API_BASE}/api/cards`, onProgress: ctx?.onProgress }), formatCard: (card) => JSON.stringify(card, null, 2), getFilename: () => 'affix-card.json' }); } catch (error) { console.error('Could not initialize JSON card module:', error); showNotice(t().jsonModuleUnavailable, 'error'); } $('resetBtn')?.addEventListener('click', async () => { const confirmed = await (window.InteralUI?.confirmReset?.({ message: t().resetConfirm }) ?? Promise.resolve(window.confirm(t().resetConfirm))); if (!confirmed) return; resetLocalState(); window.InteralUI?.resetPageState?.({ message: t().resetConfirm, skipConfirm: true, storageKeys: AFFIXES_STORAGE_KEYS }); });
  ['formInput', 'meaningInput', 'commentInput'].forEach((id) => $(id).addEventListener('input', () => { invalidateAffixesResult(); updateStateControls(); })); $('morphemeTypeInput').addEventListener('change', () => { invalidateAffixesResult(); updateStateControls(); });
  document.addEventListener('interal:formdraftrestore', () => { updateStateControls(); if (lastAnalysis) renderAnalysis(lastAnalysis); if (hadShortShareParamOnLoad) showNotice(t().restoreSuccess, 'success'); }); setTimeout(() => { if (hadShortShareParamOnLoad && new URLSearchParams(location.search).has('s')) showNotice(t().restoreError, 'error'); updateStateControls(); }, 1800); document.addEventListener('interal:languagechange', () => { document.documentElement.lang = currentLang(); applyI18n(); updateStateControls(); });
});
