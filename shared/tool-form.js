/* Input feedback without altering the calculator validation or calculation logic. */
(() => {
  'use strict';
  function clear(field) {
    if (!field) return;
    const id = field.id + '-stage4-error';
    document.getElementById(id)?.remove();
    field.removeAttribute('aria-invalid');
    const old = (field.getAttribute('aria-describedby') || '').split(/\s+/).filter(x => x && x !== id);
    if (old.length) field.setAttribute('aria-describedby', old.join(' '));
    else field.removeAttribute('aria-describedby');
  }
  function show(fieldId, message, focus = true) {
    const field = document.getElementById(fieldId);
    if (!field) return false;
    clear(field);
    const error = document.createElement('p');
    error.id = fieldId + '-stage4-error';
    error.className = 'stage4-error';
    error.setAttribute('role', 'alert');
    error.textContent = message;
    field.insertAdjacentElement('afterend', error);
    field.setAttribute('aria-invalid', 'true');
    field.setAttribute('aria-describedby', [field.getAttribute('aria-describedby'), error.id].filter(Boolean).join(' '));
    if (focus) field.focus();
    return false;
  }
  function requireFields(ids, message) {
    let first = true;
    let valid = true;
    for (const id of ids) {
      const field = document.getElementById(id);
      if (!field) continue;
      clear(field);
      if (!field.value.trim()) { show(id, message, first); first = false; valid = false; }
    }
    return valid;
  }
  function reset() { document.querySelectorAll('[aria-invalid="true"]').forEach(field => { if (document.getElementById(field.id + '-stage4-error')) clear(field); }); }
  ['input','change'].forEach(event => document.addEventListener(event, e => {
    if (e.target?.id && document.getElementById(e.target.id + '-stage4-error')) clear(e.target);
  }));
  document.addEventListener('interal:languagechange', reset);
  document.addEventListener('click', event => { if (event.target.closest?.('#resetBtn')) reset(); });
  window.InteralToolForm = Object.freeze({ show, requireFields, reset });
})();
