import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const pages = ['associativvordes','affixes','altervordes','grammaticebrevivordes','indoeuropanvordes','internationalismes','vordesofcommunites'];
for (const page of pages) {
  const html = await readFile(page + '/index.html', 'utf8');
  assert.match(html, /shared\/tool-form\.css\?v=/);
  assert.match(html, /shared\/tool-form\.js\?v=/);
  assert.match(html, /stage4-form/);
  assert.match(html, /id="jsonCardModal"/);
  if (['grammaticebrevivordes','vordesofcommunites','internationalismes'].includes(page)) {
    assert.ok(html.indexOf('id="resultSection"') < html.indexOf('id="evidenceSection"'));
  }
  if (page === 'internationalismes') {
    assert.ok(html.indexOf('id="evidenceBox"') < html.indexOf('id="semanticConfirmed"'));
    const js = await readFile(page + '/script.js', 'utf8');
    assert.match(js, /state\.semanticConfirmed = target\.checked === true; render\(\)/);
    assert.doesNotMatch(js, /state\.semanticConfirmed = target\.checked === true; resetSuccessfulCheck/);
  }
  if (page === 'indoeuropanvordes') assert.ok(html.indexOf('id="tableWrap"') < html.indexOf('id="semanticOk"'));
}
const css = await readFile('shared/tool-form.css','utf8');
assert.match(css, /repeat\(2, minmax\(0, 1fr\)\)/);
assert.match(css, /max-width: 640px/);
assert.match(css, /focus-visible/);
console.log('Shared forms: seven routes, result order, semantic confirmation, responsive fields and JSON modal verified.');
