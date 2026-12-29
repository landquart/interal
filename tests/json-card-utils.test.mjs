import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { CARD_PREFIXES, buildPublicCardPayload, createCardId, getPayloadSizeBytes, getSupabaseConstraint, MAX_PAYLOAD_BYTES } from '../api/cards.js';

const readRepoFile = file => fs.readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');

function el(disclosureTarget) {
  const attributes = new Map();
  return {
    style: { setProperty() {}, removeProperty() {}, getPropertyValue() { return ''; } },
    dataset: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    setAttribute(name, value) { attributes.set(name, value); },
    getAttribute(name) { return attributes.get(name) ?? null; },
    removeAttribute(name) { attributes.delete(name); },
    append() {}, appendChild() {}, prepend() {}, remove() {}, addEventListener() {},
    querySelector(selector) {
      if (selector === '[data-instruments-menu]') return el('interal-desktop-instrument-pages');
      const child = el();
      if (selector === '.instrument-disclosure') {
        child.setAttribute('aria-controls', disclosureTarget || 'interal-instrument-pages');
      }
      return child;
    },
    querySelectorAll() { return []; },
    focus() {}, click() {},
    textContent: '', value: '', checked: false, hidden: false, disabled: false
  };
}
function loadUi(){
  const elements = { 'interal-desktop-instrument-pages': el(), 'interal-instrument-pages': el() };
  const alerts=[]; const calls=[];
  const currentScript = el();
  currentScript.src = 'http://localhost/shared/ui.js?v=contact-types-20260713-1';
  class MockXMLHttpRequest {
    open(method, url) { this.method = method; this.url = url; }
    send() {
      const path = new URL(this.url).pathname.replace(/^\//, '');
      try {
        this.responseText = readRepoFile(decodeURIComponent(path));
        this.status = 200;
      } catch {
        this.responseText = '';
        this.status = 404;
      }
    }
  }
  const context={ console, performance: { now: () => 0 }, calls, alert:(msg)=>alerts.push(msg), setTimeout, clearTimeout, requestAnimationFrame:(fn)=>setTimeout(fn,0), CustomEvent:class{constructor(type,init){this.type=type;this.detail=init?.detail}}, location:{hostname:'localhost', pathname:'/internationalismes/', origin:'http://localhost'}, navigator:{clipboard:{writeText:async()=>{}}}, localStorage:{getItem(){return null}, setItem(){}, removeItem(){}}, Blob:class{}, URL:Object.assign(URL,{createObjectURL(){return 'blob:'}, revokeObjectURL(){}}), TextEncoder, XMLHttpRequest:MockXMLHttpRequest, fetch:async()=>({ok:true,json:async()=>({ok:true,id:'in_123456789abc',section:'internationalismes',status:'pending'})}), document:{currentScript, dispatchEvent(){}, documentElement:{lang:'ru', dataset:{}, classList:{add(){}, remove(){}, toggle(){}, contains(){return false}}, style:{setProperty(){}}}, head:{appendChild(){}, append(){}}, body:{appendChild(){}, append(){}, prepend(){}, classList:{add(){}, remove(){}, toggle(){}, contains(){return false}}}, createElement(){return el()}, querySelector(sel){return sel.includes('data-interal-ui-loader')?currentScript:null}, querySelectorAll(){return []}, getElementById(id){return elements[id]||null}, addEventListener(){}}, window:null };
  context.addEventListener=()=>{}; context.removeEventListener=()=>{}; context.matchMedia=()=>({matches:false, addEventListener(){}, removeEventListener(){}}); context.window=context; vm.createContext(context); vm.runInContext(readRepoFile('shared/ui.js'), context); return {context,elements,alerts,calls};
}
const okResponse=(data)=>({ok:true,status:200,json:async()=>data});
const badResponse=(error,status=500,code='SUPABASE_INSERT_FAILED')=>({ok:false,status,json:async()=>({ok:false,error,code})});

const {context,calls}=loadUi();
const { extractSavedCard, createCardOnServer, validateCardId } = context.window.InteralJsonCards;
const draft={section:'internationalismes', interal:{word:'test'}};

const storage = new Map();
context.localStorage = { getItem(key){ return storage.has(key) ? storage.get(key) : null; }, setItem(key, value){ storage.set(key, String(value)); }, removeItem(key){ storage.delete(key); } };
const authorStorage = context.window.InteralJsonCardModal;
assert.equal(authorStorage.saveAuthorData({ displayName: 'Landquart', contactType: 'telegram', contactValue: '@username' }), true);
assert.equal(JSON.stringify(authorStorage.readSavedAuthorData()), JSON.stringify({ version: 1, displayName: 'Landquart', contactType: 'telegram', contactValue: '@username' }));
assert.equal(authorStorage.hasSavedAuthorData(), true);
authorStorage.clearSavedAuthorData();
assert.equal(authorStorage.readSavedAuthorData(), null);
storage.set('interal:json-card-author:v1', '{broken');
assert.equal(authorStorage.readSavedAuthorData(), null);
assert.equal(storage.has('interal:json-card-author:v1'), false);
assert.equal(authorStorage.saveAuthorData({ displayName: '', contactType: 'telegram', contactValue: '' }), false);
assert.equal(authorStorage.saveAuthorData({ displayName: 'Name', contactType: 'unknown', contactValue: 'value', token: 'secret' }), true);
assert.equal(JSON.stringify(authorStorage.readSavedAuthorData()), JSON.stringify({ version: 1, displayName: 'Name', contactType: 'telegram', contactValue: 'value' }));

assert.equal(context.window.InteralJsonDiagnostics.getStatus().version, 'contact-types-20260713-1');
assert.equal(JSON.stringify(context.window.InteralJsonDiagnostics.getStatus().helpers), JSON.stringify(['extractSavedCard','createCardOnServer','validateCardId','publicJsonError']));
assert.equal(extractSavedCard({id:'in_123456789abc', section:'internationalismes', status:'pending', discussionId:'card-in_123456789abc'}, draft).discussionId, undefined);
assert.equal(extractSavedCard({id:'in_123456789abc', section:'internationalismes', status:'pending', card:{payload:{version:'1.0'}}}, draft).id, 'in_123456789abc');
assert.throws(() => extractSavedCard({ok:true}, draft), /server did not return/);
assert.throws(()=>validateCardId({id:'av_123456789abc'}, 'internationalismes'), /another section/);

context.fetch=async(url,opts)=> { calls.push({url:String(url),opts}); return okResponse({ok:true,id:'in_123456789abc',section:'internationalismes',status:'pending'}); };
let saved=await createCardOnServer(draft,{section:'internationalismes',title:'test'});
assert.equal(saved.id,'in_123456789abc');
assert.equal(saved.persistence, undefined);
assert.equal(calls.length, 1);
assert.equal(calls[0].opts.method, 'POST');
assert.ok(!calls.some((call)=>call.url.includes(['cards','next','id'].join('-'))));

calls.length=0;
context.fetch=async(url)=>{ calls.push({url:String(url)}); return badResponse('Invalid title',400,'INVALID_TITLE'); };
await assert.rejects(createCardOnServer(draft,{section:'internationalismes',title:'test'}), /Invalid title/);
assert.equal(calls.length, 1);
assert.ok(!calls.some((call)=>call.url.includes(['cards','next','id'].join('-'))));

calls.length=0;
context.fetch=async(url)=>{ calls.push({url:String(url)}); return badResponse('Card persistence failed',500,'SUPABASE_INSERT_FAILED'); };
await assert.rejects(createCardOnServer(draft,{section:'internationalismes',title:'test'}), /Card persistence failed/);
assert.ok(!calls.some((call)=>call.url.includes(['cards','next','id'].join('-'))));

for (const [section,prefix] of Object.entries(CARD_PREFIXES)) {
  const id = createCardId(section);
  assert.match(id, new RegExp(`^${prefix}_[0-9A-Za-z]{12}$`));
  assert.doesNotMatch(id, new RegExp(`^${prefix}_0{12}$`));
}
assert.throws(() => createCardId('in'), /Invalid card section/);

const publicPayload = buildPublicCardPayload({ id:'client', section:'internationalismes', status:'draft', discussionId:'card-client', persistence:{saved:true}, created_at:'client-time', created_at_source:'device', version:'1.0', card_type:'vord_card', vord_type:'in', interal:{word:'test'}, author:null, empty:'', risks:[] }, 'in_123456789abc');
assert.deepEqual(Object.keys(publicPayload).slice(0, 5), ['id','version','card_type','vord_type','status']);
assert.equal(publicPayload.id, 'in_123456789abc');
assert.equal(publicPayload.section, undefined);
assert.equal(publicPayload.discussionId, undefined);
assert.equal(publicPayload.persistence, undefined);
assert.equal(publicPayload.created_at_source, undefined);
assert.equal(publicPayload.author, undefined);
assert.equal(publicPayload.risks, undefined);
assert.match(publicPayload.created_at, /^\d{4}-\d{2}-\d{2}T/);

assert.ok(getPayloadSizeBytes({x:'a'.repeat(MAX_PAYLOAD_BYTES + 1)}) > MAX_PAYLOAD_BYTES);
assert.equal(getSupabaseConstraint({ constraint: 'cards_id_check' }), 'cards_id_check');
assert.equal(getSupabaseConstraint({ message: 'new row for relation "cards" violates check constraint "cards_id_check"' }), 'cards_id_check');

const htmlFiles = ['internationalismes/index.html','indoeuropanvordes/index.html','associativvordes/index.html','vordesofcommunites/index.html','grammaticebrevivordes/index.html','altervordes/index.html','affixes/index.html'];
for (const file of htmlFiles) {
  const html = readRepoFile(file);
  assert.match(html, /shared\/ui\.js\?v=[a-z0-9-]+-\d{8}-\d+(?=["'])/);
  assert.doesNotMatch(html, new RegExp(['cards-primary-id-fix','20260711','1'].join('-')));
}
const uiCore = readRepoFile('shared/ui-core.js');
assert.match(uiCore, /INTERAL_JSON_MODULE_VERSION = 'contact-types-20260713-1'/);
assert.doesNotMatch(uiCore, new RegExp(['createFallbackCardId','isFallbackEligibleError','checkHealth','createLocalOnlyCard'].join('|')));

const pageSections = {
  'internationalismes/script.js': 'internationalismes',
  'associativvordes/script.js': 'associativvordes',
  'vordesofcommunites/script.js': 'vordesofcommunites',
  'grammaticebrevivordes/script.js': 'grammaticebrevivordes',
  'altervordes/script.js': 'altervordes',
  'affixes/script.js': 'affixes',
  'indoeuropanvordes/index.html': 'indoeuropanvordes'
};
for (const [file, section] of Object.entries(pageSections)) {
  assert.match(readRepoFile(file), new RegExp(`section:\\s*['\"]${section}['\"]|CARD_SECTION\\s*=\\s*['\"]${section}['\"]`));
}

const jsonTextSources = [
  'shared/ui-core.js',
  'internationalismes/script.js',
  'associativvordes/script.js',
  'vordesofcommunites/script.js',
  'grammaticebrevivordes/script.js',
  'altervordes/script.js',
  'affixes/script.js',
  'indoeuropanvordes/index.html'
];
for (const file of jsonTextSources) {
  const source = readRepoFile(file);
  assert.match(source, /Remember for future cards/);
  assert.match(source, /Delete saved data/);
}
