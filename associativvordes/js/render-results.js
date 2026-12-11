import { classifyScore, normalizeLanguageStatus } from './association-analyzer.js';
import { finiteNumberOrNull } from '../../shared/finite-number.mjs';
import { aggregateIpmFromBreakdown, categoryIpmInterval } from './ipm-aggregate.js';

export function formatIpmInterval(interval) {
  if (!interval || !Number.isFinite(interval.min)) return '—';
  const fmt = n => Number(n.toPrecision(10)).toString();
  if (interval.max === null) return '≥ ' + fmt(interval.min);
  if (interval.min === interval.max) return fmt(interval.min);
  return fmt(interval.min) + '–' + fmt(interval.max);
}

export function formatMetric(value, digits = 1) {
  if (finiteNumberOrNull(value) === null) return '—';
  return Number(value).toFixed(digits);
}

export function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

export function matchTypeLabel(type, lang = 'ru') {
  const labels = lang === 'en' ? { exact: 'exact', special: 'family branch', family: 'indexed family' } : { exact: 'точное', special: 'ветвь семейства', family: 'индексированное семейство' };
  return labels[type] || '—';
}

export function categoryLabel(category, lang = 'ru') {
  const labels = lang === 'en' ? {
    subtitles: 'subtitles', normative: 'normative corpus', web: 'web corpus', mixed: 'mixed corpus'
  } : {
    subtitles: 'субтитры', normative: 'нормативный корпус', web: 'веб-корпус', mixed: 'смешанный корпус'
  };
  return labels[category] || (category || '—');
}

export function warningLabel(code, lang = 'ru') {
  const labels = lang === 'en' ? {
    candidate_found_but_frequency_zero: 'Candidate was found, but its frequency is zero.',
    duplicate_runtime_entry: 'Duplicate runtime entry was ignored.',
    partial_source_data: 'Source metadata is incomplete.',
    qwen_partial_failure: 'Qwen analysis partially failed.',
    sources_truncated: 'Source list was truncated in saved state.',
    missing_category: 'Source category is missing.'
  } : {
    candidate_found_but_frequency_zero: 'Кандидат найден, но частотность равна нулю.',
    duplicate_runtime_entry: 'Дубликат runtime-записи был пропущен.',
    partial_source_data: 'Метаданные источника неполные.',
    qwen_partial_failure: 'Анализ Qwen частично не выполнен.',
    sources_truncated: 'Список источников был обрезан в сохранённом состоянии.',
    missing_category: 'Не указана категория источника.'
  };
  return labels[code] || (lang === 'en' ? 'Diagnostic warning.' : 'Диагностическое предупреждение.');
}

function sourceFileName(source) {
  const value = source?.file ?? source?.filename ?? source?.path ?? source?.source ?? source?.id ?? '';
  const normalized = String(value || '').replace(/\\/g, '/');
  return normalized.split('/').filter(Boolean).pop() || normalized || '—';
}

function sourceCategory(source) { return source?.category ?? null; }
function sourceIpm(source) { return typeof source?.ipm === 'number' && Number.isFinite(source.ipm) ? source.ipm : null; }

export function summarizeCandidateSources(sources = []) {
  const safeSources = Array.isArray(sources) ? sources : [];
  const categories = new Set();
  const ipmByCategory = {};
  const ids = [];
  const details = [];
  const warnings = [];
  for (const source of safeSources) {
    const file = sourceFileName(source);
    const category = sourceCategory(source);
    const ipm = sourceIpm(source);
    ids.push(file);
    details.push({ file, category, ipm });
    if (category) categories.add(category); else warnings.push('missing_category');
    if (!category || file === '—' || ipm == null) warnings.push('partial_source_data');
    if (category && ipm != null) ipmByCategory[category] = (ipmByCategory[category] || 0) + ipm;
  }
  return { count: safeSources.length, ids, details, categories: [...categories], ipmByCategory, warnings: [...new Set(warnings)] };
}

export function formatSimilarity(value, digits = 1) {
  if (finiteNumberOrNull(value) === null) return '—';
  return `${(Number(value) * 100).toFixed(digits)}%`;
}

// A direct lookup can have a complete source roster even when the candidate
// was entered manually and has no index sources. Use one representation only.
function profileSources(breakdown) {
  const sources = [];
  for (const [category, details] of Object.entries(breakdown)) {
    if (!categoryIpmInterval(details) || !Array.isArray(details.source_ids) ||
        details.source_ids.length !== details.files_count) return null;
    for (const [i, id] of details.source_ids.entries()) {
      if (typeof id !== 'string' || !id) return null;
      const interval = details.ipm_intervals[i];
      sources.push({ id, category, interval, ipm: interval.min === interval.max ? interval.min : null });
    }
  }
  return sources.length ? sources : null;
}

function formatSourceIpm(value) {
  if (!Number.isFinite(value)) return '—';
  return Number(value.toFixed(3)) === value ? value.toFixed(3) : value.toString();
}

export function renderCandidateEvidenceDetails(item = {}, labels = {}, lang = 'ru', { sourceLimit = 5, developerDiagnostics = false } = {}) {
  const match = item.match || null;
  const analysisWarnings = Array.isArray(item.analysis?.warnings) ? item.analysis.warnings : [];
  const itemWarnings = Array.isArray(item.warnings) ? item.warnings : [];
  const breakdown = item.analysis?.frequency?.category_breakdown || item.frequencyProfile?.category_breakdown || item.category_breakdown || {};
  const roster = profileSources(breakdown);
  const sourceSummary = summarizeCandidateSources(roster ?? item.sources);
  const sourceCount = !roster && item.sources_truncated && Number.isFinite(Number(item.source_count)) ? Math.max(sourceSummary.count, Number(item.source_count)) : sourceSummary.count;
  const truncationWarnings = !roster && item.sources_truncated ? ['sources_truncated'] : [];
  const warnings = [...new Set([...itemWarnings, ...sourceSummary.warnings, ...truncationWarnings, ...analysisWarnings])];
  const shownSources = sourceSummary.details.slice(0, sourceLimit);
  const more = Math.max(0, sourceCount - shownSources.length);
  const t = lang === 'en' ? {
    matchType: 'Match type', fragment: 'Fragment', distance: 'Distance', similarity: 'Similarity', frequencyScore: 'frequency_score', sourceCount: 'Sources', shown: 'Shown', more: 'More', sourceIds: 'Source files', categories: 'Categories', ipmByCategory: 'IPM by category', categoryScore: 'category_score', categoryWeight: 'category_weight', warnings: 'Warnings', warningCodes: 'Warning codes'
  } : {
    matchType: 'Тип совпадения', fragment: 'Фрагмент', distance: 'Distance', similarity: 'Similarity', frequencyScore: 'frequency_score', sourceCount: 'Источники', shown: 'Показано', more: 'Ещё', sourceIds: 'Файлы источников', categories: 'Категории', ipmByCategory: 'IPM по категориям', categoryScore: 'category_score', categoryWeight: 'category_weight', warnings: 'Предупреждения', warningCodes: 'Коды предупреждений'
  };
  const sourceEntries = shownSources.map((source, i) => {
    const interval = roster?.[i].interval;
    const ipm = interval && interval.min !== interval.max
      ? (interval.min === 0 && interval.max === null ? '—' : formatIpmInterval(interval))
      : formatSourceIpm(source.ipm);
    return `${escapeHtml(source.file)} <span class="muted">— ${escapeHtml(categoryLabel(source.category, lang))} · IPM ${ipm}</span>`;
  });
  const categoryEntries = sourceSummary.categories.map(category => `${escapeHtml(categoryLabel(category, lang))} <span class="mono">(${escapeHtml(category)})</span>`);
  const aggregate = aggregateIpmFromBreakdown(breakdown);
  const rosterEntries = Object.entries(breakdown).filter(([, details]) => categoryIpmInterval(details) !== null);
  const ipmEntries = rosterEntries.length
    ? rosterEntries.map(([category, details]) => `${escapeHtml(categoryLabel(category, lang))}: ${formatIpmInterval(categoryIpmInterval(details))}`)
    : Object.entries(sourceSummary.ipmByCategory).map(([category, ipm]) => `${escapeHtml(categoryLabel(category, lang))}: ${formatSourceIpm(ipm)} (${lang === 'en' ? 'observed sum' : 'сумма наблюдений'})`);
  const warningText = warnings.length ? warnings.map(code => escapeHtml(warningLabel(code, lang))).join('<br>') : '—';
  const warningCodes = developerDiagnostics && warnings.length ? `<dt>${t.warningCodes}</dt><dd class="mono">${warnings.map(escapeHtml).join('<br>')}</dd>` : '';
  return `
                <dt>${t.matchType}</dt><dd>${escapeHtml(matchTypeLabel(match?.type, lang))}</dd>
                <dt>${t.fragment}</dt><dd>${escapeHtml(match?.fragment ?? '—')}</dd>
                <dt>${t.distance}</dt><dd>${formatMetric(match?.distance, 0)}</dd>
                <dt>${t.similarity}</dt><dd>${formatSimilarity(match?.similarity, 1)}</dd>
                <dt>${t.frequencyScore}</dt><dd>${formatMetric(item.analysis?.frequency?.frequency_score ?? item.frequency_score, 2)}</dd>
                <dt>${t.sourceCount}</dt><dd>${sourceCount}<br><span class="muted">${t.shown}: ${shownSources.length}; ${t.more}: ${more}</span></dd>
                <dt>${t.sourceIds}</dt><dd>${sourceEntries.length ? sourceEntries.join('<br>') : '—'}</dd>
                <dt>${t.categories}</dt><dd>${categoryEntries.length ? categoryEntries.join('<br>') : '—'}</dd>
                <dt>${lang === 'en' ? 'Weighted IPM (exact or interval)' : 'Взвешенный IPM (точный или интервал)'}</dt><dd>${formatIpmInterval(aggregate.combined_ipm_interval)}</dd>
                <dt>${t.ipmByCategory}</dt><dd>${ipmEntries.length ? ipmEntries.join('<br>') : '—'}</dd>
                <dt>${t.categoryScore}</dt><dd>${formatMetric(item.category_score ?? item.frequencyProfile?.category_score, 3)}</dd>
                <dt>${t.categoryWeight}</dt><dd>${formatMetric(item.category_weight ?? item.frequencyProfile?.category_weight, 3)}</dd>
                <dt>${t.warnings}</dt><dd>${warningText}</dd>
                ${warningCodes}`;
}

export function thresholdStatusLabel(status, lang = 'ru') {
  const labels = lang === 'en' ? { evaluated: 'evaluated', unavailable: 'unavailable' } : { evaluated: 'оценено', unavailable: 'нет данных' };
  return labels[status] || labels.unavailable;
}
export function thresholdStatusForResult(result) { return classifyScore(result?.final_score); }
export function semanticWarningLabel(lang = 'ru') { return lang === 'en' ? 'semantic correspondence is not confirmed' : 'семантическое соответствие не подтверждено'; }

export function languageStatusLabel(statusEntry, lang = 'ru', { short = false } = {}) {
  const status = normalizeLanguageStatus(statusEntry).status;
  const labels = lang === 'en' ? {
    idle: short ? '—' : 'Not started', loading_index: short ? 'loading…' : 'Loading index…', grouping_candidates: short ? 'grouping…' : 'Grouping candidates…', candidate_audit: short ? 'audit…' : 'Auditing candidates…', analyzing: short ? 'analyzing…' : 'Analyzing…', reviewing: short ? 'reviewing…' : 'Reviewing…', completed: short ? 'completed' : 'Completed', completed_with_warnings: short ? 'completed with warnings' : 'Completed with warnings', no_candidates: short ? 'no candidates' : 'No candidates found.', index_error: short ? 'index error' : 'The language index is unavailable.', qwen_error: short ? 'Qwen error' : 'Qwen analysis is unavailable.', incomplete: short ? 'incomplete' : 'The calculation is incomplete.', aborted: short ? 'aborted' : 'The calculation was aborted.'
  } : {
    idle: short ? '—' : 'Не начато', loading_index: short ? 'загрузка…' : 'Загрузка индекса…', grouping_candidates: short ? 'группировка…' : 'Группировка кандидатов…', candidate_audit: short ? 'аудит…' : 'Аудит кандидатов…', analyzing: short ? 'анализ…' : 'Анализируется…', reviewing: short ? 'проверка…' : 'Проверка…', completed: short ? 'готово' : 'Завершено', completed_with_warnings: short ? 'готово с предупрежд.' : 'Завершено с предупреждениями', no_candidates: short ? 'нет кандидатов' : 'Кандидаты не найдены.', index_error: short ? 'ошибка индекса' : 'Индекс языка недоступен.', qwen_error: short ? 'ошибка Qwen' : 'Анализ Qwen недоступен.', incomplete: short ? 'не завершён' : 'Расчёт не завершён.', aborted: short ? 'прерван' : 'Расчёт был прерван.'
  };
  return labels[status] || labels.idle;
}

export function swowLabel(swow) { return swow?.target_to_word?.found || swow?.word_to_target?.found ? 'SWOW direct' : 'no direct SWOW'; }
export function resultRowClasses(result) {
  return [Number(result.final_score) >= 70 ? 'is-high-final' : '', Number(result.association?.domain_shift) >= 65 ? 'is-high-domain-shift' : '', result.association?.directness == null ? 'is-qwen-missing' : '', (!result.swow?.target_to_word?.found && !result.swow?.word_to_target?.found) ? 'is-swow-missing' : ''].filter(Boolean).join(' ');
}

export function formatCount(value, lang = 'ru') {
  const number = finiteNumberOrNull(value);
  return number === null ? '—' : new Intl.NumberFormat(lang, { maximumFractionDigits: 2 }).format(number);
}

export function renderLanguageCalculationRows(rows = [], names = {}, lang = 'ru') {
  const reasons = lang === 'en' ? {
    review_required: 'Mandatory review pending', missing_A: 'A is missing', missing_P: 'P is missing'
  } : {
    review_required: 'Ожидается обязательная проверка', missing_A: 'Отсутствует A', missing_P: 'Отсутствует P'
  };
  const reviewLabels = lang === 'en' ? { pending: 'Mandatory review pending', error: 'Mandatory review failed', disabled: 'Mandatory review disabled', budget_exhausted: 'Review budget exhausted' } : { pending: 'Ожидается обязательная проверка', error: 'Ошибка обязательной проверки', disabled: 'Обязательная проверка отключена', budget_exhausted: 'Исчерпан бюджет проверки' };
  return rows.map(item => {
    const reasonText = [...new Set((item.incompleteReasons || []).map(r => r.code === 'review_required' ? `${reviewLabels[r.reviewStatus] || reasons[r.code]}${r.errorCode ? ` (${r.errorCode})` : ''}` : reasons[r.code] || r.code))].map(escapeHtml).join('; ');
    const included = lang === 'en' ? 'Included in FAᵥ' : 'Включён в FAᵥ';
    const excluded = lang === 'en' ? 'Excluded from FAᵥ' : 'Не включён в FAᵥ';
    const preliminary = lang === 'en' ? 'Primary A' : 'Первичная A';
    return `<tr><th>${escapeHtml(names[item.lang?.code] || item.lang?.name || item.lang?.code)}</th><td>${formatCount(item.speakers, lang)}</td><td>${formatCount(item.selectedCount ?? item.count, lang)}</td><td>${formatMetric(item.normalized, 2)}</td><td>${formatMetric(item.associationNormalized, 2)}</td><td>${formatCount(item.weightedScore, lang)}</td><td>${reasonText || (item.includedInFinal ? included : excluded)}${item.incomplete && finiteNumberOrNull(item.associationPreliminary) !== null ? `<br>${preliminary}: ${formatMetric(item.associationPreliminary, 2)}` : ''}</td></tr>`;
  }).join('');
}
