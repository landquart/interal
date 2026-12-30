/* Shared keyboard submission and field feedback for calculator forms. */
(() => {
  'use strict';

  function fieldControl(field) {
    return field.closest('.interal-select-modal-field')?.querySelector('.interal-select-trigger') || field;
  }

  function clear(field) {
    if (!field) return;
    const id = field.id + '-stage4-error';
    document.getElementById(id)?.remove();
    field.removeAttribute('aria-invalid');
    const control = fieldControl(field);
    control.removeAttribute('aria-invalid');
    const descriptions = (control.getAttribute('aria-describedby') || '').split(/\s+/).filter(value => value && value !== id);
    if (descriptions.length) control.setAttribute('aria-describedby', descriptions.join(' '));
    else control.removeAttribute('aria-describedby');
  }

  function show(fieldId, message, focus = true) {
    const field = document.getElementById(fieldId);
    if (!field) return false;
    clear(field);
    const control = fieldControl(field);
    const error = document.createElement('p');
    error.id = fieldId + '-stage4-error';
    error.className = 'stage4-error';
    if (!focus) error.setAttribute('role', 'alert');
    error.textContent = message;
    const group = field.closest('.interal-select-modal-field');
    (group || field).insertAdjacentElement('afterend', error);
    field.setAttribute('aria-invalid', 'true');
    control.setAttribute('aria-invalid', 'true');
    control.setAttribute('aria-describedby', [control.getAttribute('aria-describedby'), error.id].filter(Boolean).join(' '));
    if (focus) {
      if (document.activeElement === control) error.setAttribute('role', 'alert');
      control.focus();
    }
    return false;
  }

  function requireFields(ids, messages) {
    let moveFocus = true;
    for (const id of ids) {
      const field = document.getElementById(id);
      if (!field) continue;
      clear(field);
      if (!field.value.trim()) {
        show(id, typeof messages === 'string' ? messages : messages[id], moveFocus);
        moveFocus = false;
      }
    }
    return moveFocus;
  }

  function reset() {
    document.querySelectorAll('[aria-invalid="true"]').forEach(field => {
      if (document.getElementById(field.id + '-stage4-error')) clear(field);
    });
  }

  document.addEventListener('keydown', event => {
    const field = event.target;
    if (event.key !== 'Enter' || event.defaultPrevented || event.isComposing || event.repeat
        || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
        || !(field instanceof HTMLInputElement) || !['text', 'search', 'number'].includes(field.type)) return;
    const button = field.closest('body.interal-tool-page main')?.querySelector('.tool-submit-actions .interal-btn--primary');
    if (!button || (button.type === 'submit' && button.form)) return;
    event.preventDefault();
    if (!button.disabled) button.click();
  });

  ['input', 'change'].forEach(event => document.addEventListener(event, e => {
    if (e.target?.id && document.getElementById(e.target.id + '-stage4-error')) clear(e.target);
  }));
  const statusMessages = {
    ru: { busy: 'Проверяем данные…', failed: 'Не удалось завершить проверку. Нажмите кнопку проверки ещё раз.', complete: 'Результат проверки готов.' },
    en: { busy: 'Checking…', failed: 'The check could not be completed. Press the check button to try again.', complete: 'The result is ready.' }
  };

  let statusDetail;
  function setStatus(state, detail) {
    const target = document.getElementById('tool-status');
    if (!target) return;
    statusDetail = detail;
    if (state) target.dataset.state = state;
    else delete target.dataset.state;
    const language = document.documentElement.lang === 'en' ? 'en' : 'ru';
    const message = statusDetail?.(language) || statusMessages[language][state] || '';
    if (target.textContent !== message) target.textContent = message;
  }

  document.addEventListener('interal:languagechange', () => {
    reset();
    setStatus(document.getElementById('tool-status')?.dataset.state, statusDetail);
  });
  document.addEventListener('input', event => {
    if (event.target.closest?.('main') && document.getElementById('tool-status')?.dataset.state !== 'busy') setStatus();
  });
  document.addEventListener('click', event => { if (event.target.closest?.('#resetBtn')) reset(); });
  window.InteralToolForm = Object.freeze({ show, requireFields, reset, setStatus, clear: id => clear(document.getElementById(id)) });
})();
