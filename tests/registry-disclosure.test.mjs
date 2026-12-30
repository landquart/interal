import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const html = await readFile('registre/index.html', 'utf8');
const registry = JSON.parse(await readFile('cards/registry.json', 'utf8'));
assert.match(html, /id="registry-filter-toggle"[^>]*aria-expanded="false"[^>]*aria-controls="registry-filter-panel"/);
assert.match(html, /id="registry-filter-panel" hidden/);
assert.match(html, /id="registry-active-filters" hidden/);
assert(!html.includes('confirmReset') && !html.includes('window.confirm'));
const script = html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>'));

class Element {
  constructor(tag = 'div') { this.tagName = tag; this.children = []; this.events = {}; this.dataset = {}; this.attrs = {}; this.value = ''; this.hidden = false; this.open = false; this.isConnected = true; this._text = ''; this.className = ''; this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } }; }
  set textContent(value) { this._text = value; this.children = []; }
  get textContent() { return this._text + this.children.map(x => x.textContent).join(''); }
  append(...items) { this.children.push(...items); }
  appendChild(item) { this.append(item); return item; }
  replaceChildren(...items) { this.children = items; if (this.tagName === 'select') this.value = items[0]?.value || ''; }
  setAttribute(name, value) { this.attrs[name] = value; }
  addEventListener(name, fn) { (this.events[name] ??= []).push(fn); }
  dispatch(name) { for (const fn of this.events[name] || []) fn({target:this}); }
  focus() { doc.activeElement = this; }
}
const nodes = new Map([...html.matchAll(/<([a-z]+)[^>]*\bid="([^"]+)"[^>]*>/g)].map(([source, tag, id]) => { const el = new Element(tag); el.hidden = / hidden(?:\s|>)/.test(source); return [id, el]; }));
const byId = id => nodes.get(id);
const doc = { documentElement: {}, activeElement: null, createElement: tag => new Element(tag), getElementById: byId, querySelectorAll: () => [], querySelector: () => new Element(), events: {}, addEventListener(name, fn) { this.events[name] = fn; } };
let lang = 'ru';
const storage = { getItem: () => lang };
const fetch = async () => ({ok:true,json:async()=>registry});
new Function('document','window','localStorage','fetch','navigator','location',script)(doc,{},storage,fetch,{}, { hash: '#registry-search' });
for (let i=0;i<5;i++) await Promise.resolve();
const list = byId('registry-list'), search = byId('registry-search'), toggle = byId('registry-filter-toggle'), panel = byId('registry-filter-panel'), chips = byId('registry-active-filters');
assert.equal(doc.activeElement, search);
assert.equal(list.children.length, registry.cards.length);
assert.equal(panel.hidden,true);
toggle.dispatch('click'); assert.equal(panel.hidden,false); assert.equal(toggle.attrs['aria-expanded'],'true');
toggle.dispatch('click'); assert.equal(panel.hidden,true);
const first = registry.cards[0];
search.value=first.word; search.dispatch('input');
assert.equal(list.children.length,registry.cards.filter(c=>c.search_blob.toLowerCase().includes(first.word.toLowerCase())).length);
assert.equal(chips.children.length,1);
byId('registry-type').value=first.vord_type_code; byId('registry-type').dispatch('change');
assert.equal(chips.children.length,2);
assert(list.children.length > 0);
chips.children[1].dispatch('click'); assert.equal(byId('registry-type').value,'');
search.value='zzzzzz-no-match'; search.dispatch('input'); assert.equal(list.children.length,0);
assert.equal(byId('registry-message').hidden,false); byId('registry-message').children[0].dispatch('click');
assert.equal(list.children.length,registry.cards.length); assert.equal(chips.hidden,true);
const card=list.children[0], detail=card.children[1];
assert.equal(detail.tagName,'details'); assert.equal(detail.children[0].tagName,'summary'); assert.equal(detail.open,false);
assert.equal(card.children[0].children[0].children[2].className,'card-translation');
assert(!detail.children[1].children.some(r=>['Тип слова','Часть речи','Перевод','PI'].includes(r.children[0].textContent)));
detail.open=true; detail.dispatch('toggle');
lang='en'; doc.events['interal:languagechange']({});
assert.equal(list.children[0].children[1].open,true);
assert.equal(list.children[0].children[1].children[0].textContent,'Details');
byId('registry-author').value='impossible'; byId('registry-author').dispatch('input');
assert.equal(list.children.length,0); byId('registry-reset').dispatch('click');
assert.equal(list.children.length,registry.cards.length);
console.log('Registry search, filters, clear, details and localization smoke test passed');
