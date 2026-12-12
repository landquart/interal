import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { calculateIntervals, createIndexLoader, loadIndex, productionIndependentContract as locked }
  from '../associativvordes/audit/experimental-index/ipm-rnc-20261212/load-index.mjs';

const file = fileURLToPath(new URL('../associativvordes/audit/experimental-index/ipm-rnc-20261212/load-index.mjs', import.meta.url));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const score = value => Math.min(100, 100 * Math.log10(1 + value) / Math.log10(301));
const near = (a,b) => assert.ok(Math.abs(a-b) < 1e-12, [a,b].join(' != '));
const oldRNC = 'ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json';
const currentRNC = 'ru/observations/rnc-main-426191860-20261212.ipm6.json';
const d344IDs = locked.sources.map(s=>s.id);
const sources = locked.sources.map(source => ({ ...source, sha256: source.sha256 ?? 'e'.repeat(64) }));
const proofLanguages = [...locked.languages];
const firstId = 'et11:lexeme:31';

function fixture(t, withEvidence = false) {
  // Fixtures are a synthetic subset with the same 23-source lock rules, not an
  // alternate production contract that could be enabled from the CLI.
  const path = mkdtempSync(join(tmpdir(), 'interal-ipm-loader-test-'));
  t.after(() => rmSync(path, { recursive:true, force:true }));
  const exactHead = 0.234636; // 100 examples within 426,191,860 tokens.
  const sourceProof = JSON.stringify({
    schema:'interal-targeted-lemma-counts/1',source:currentRNC,tokens:426191860,texts:140695,
    preferred_analyses:true,complete_vocabulary:false,
    observations:{'альтер эго':{count:100,ipm:exactHead,ids:[firstId]}},
  });
  const testSources = structuredClone(sources);
  if (withEvidence) {
    mkdirSync(join(path,'ru','observations'),{recursive:true});
    writeFileSync(join(path,currentRNC),sourceProof);
    testSources.find(s=>s.id===currentRNC).sha256=sha(sourceProof);
  }
  const rows = new Map(locked.languages.map((lang, i) => {
    const word = {ru:'альтер эго',fr:'café'}[lang] ?? 'test';
    const id = lang === 'ru' ? firstId : `et11:lexeme:${100+i}`;
    const src = sources.filter(s => s.lang === lang).map(s => {
      const col = s.category;
      const n = lang === 'ru' && col === 'normative' ? (withEvidence ? exactHead : 12) : 3;
      return {id:s.id,lo:n,hi:n,point:null,head:col==='normative' && !withEvidence ? 100:n,status:'observed'};
    });
    if (lang === 'ru') {
      src.find(s => s.id.endsWith('min100_ipm6.json')).lo = 0;
      src.find(s => s.id.endsWith('min100_ipm6.json')).hi = null;
      src.find(s => s.id.endsWith('min100_ipm6.json')).head = null;
    }
    const input = src.map(o => ({...o, category: sources.find(s => s.id===o.id).category}));
    return [lang, [{id, lang, word, sources:src, ...calculateIntervals(input), A:[null,null], P:[null,null]}]];
  }));
  const contract = {
    ...locked, sources:testSources, lexemes: 6, pairs: 23, lockedRncData: withEvidence,
    identity: Object.fromEntries([...rows].map(([l, [r]])=>[l,{rows:1,sha256:sha(JSON.stringify([r.id,r.word])+'\n')}])),
  };
  const manifest = {schema: locked.schema, profile: locked.profile, sources:structuredClone(testSources), files:{}};
  function flush() {
    for (const [lang, entries] of rows) {
      const content = entries.map(row=>JSON.stringify(row)+'\n').join('');
      writeFileSync(join(path, lang+'.jsonl'), content);
      manifest.files[lang] = {rows:entries.length,sha256:sha(content)};
    }
    writeFileSync(join(path, 'profiles.json'), JSON.stringify(manifest));
  }
  flush();
  return {path, rows, flush, manifest, load:createIndexLoader(contract), contract};
}

test('migrated D344 roster has one Russian normative source and exactly 14,440 identities', () => {
  assert.deepEqual(proofLanguages,['de','en','es','fr','it','ru']);
  assert.equal(locked.sources.length, 23);
  assert.equal(d344IDs.includes(oldRNC), false);
  assert.equal(new Set(d344IDs).size,23);
  assert.equal(locked.sources.find(s=>s.id===currentRNC).category,'normative');
  assert.equal(locked.sources.find(s=>s.id===currentRNC).sha256,'78ac2738ec349b8a8fb4135aa927bc044861a35411cf70796c5a7d37e0e2ad2d');
  assert.equal(locked.sources.filter(s=>s.lang==='ru'&&s.category==='normative').length,1);
  assert.equal(Object.values(locked.identity).reduce((a,r)=>a+r.rows,0),14440);
  assert.equal(Object.entries(locked.identity).reduce((a,[l,n])=>a+n.rows*locked.sources.filter(s=>s.lang===l).length,0),56650);
});

test('mean within source category precedes F; French web uses both files', () => {
  const values = [
    {category:'subtitles',lo:3,hi:3},
    {category:'normative',lo:0,hi:0},
    {category:'web',lo:0,hi:0},
    {category:'web',lo:6,hi:12},
  ];
  const p = calculateIntervals(values);
  assert.deepEqual(p.ipm,[2,3]);
  near(p.F[0],(score(3)+score(3))/3);
  near(p.F[1],(score(3)+score(6))/3);
  assert.throws(()=>calculateIntervals([{category:'other',lo:1,hi:2}]), /Unknown frequency category/);
});

test('unknowns propagate; weights only renormalize across available categories; outward endpoints are exact', () => {
  let p = calculateIntervals([
    {category:'subtitles',lo:3,hi:3}, {category:'normative',lo:12,hi:12}, {category:'web',lo:0,hi:null}
  ]);
  assert.deepEqual(p.ipm,[5,null]);
  near(p.F[0],(score(3)+score(12))/3);
  near(p.F[1],(score(3)+score(12)+100)/3);
  p = calculateIntervals([{category:'web',lo:2,hi:2},{category:'mixed',lo:10,hi:10}]);
  assert.deepEqual(p.ipm,[4,4]);
  near(p.F[0],0.75*score(2)+0.25*score(10));
  p = calculateIntervals([
    {category:'subtitles',lo:0.1,hi:0.1}, {category:'normative',lo:0,hi:0}, {category:'web',lo:0,hi:0},
  ]);
  assert.deepEqual(p.ipm,[0.03333333333333333,0.03333333333333334]);
  p=calculateIntervals([{category:'web',lo:Number.MIN_VALUE,hi:Number.MIN_VALUE},{category:'normative',lo:0,hi:0}]);
  assert.deepEqual(p.ipm,[0,Number.MIN_VALUE]);
});

test('atomic index reads all languages and preserves ID+meaning and measured head separately', t => {
  const data = fixture(t);
  const a = data.load(data.path);
  assert.equal(a.lexemes,6);
  assert.equal(a.sourcePairs,23);
  assert.equal(a.files.ru.rows,1);
  assert.deepEqual(a.get('ru',firstId,'альтер эго').ipm,[5,null]);
  assert.equal(a.get('ru',firstId,'альтер-эго'),null);
  assert.equal(a.get('en',firstId,'альтер эго'),null);
  assert.equal(a.lookup('fr','cafe\u0301')[0].word,'café');
  assert.deepEqual(a.lookup('xx','test'),[]);
  const norm = a.get('ru',firstId).sources.find(s=>s.id===currentRNC);
  assert.equal(norm.head,100); assert.equal(norm.lo,12); assert.equal(norm.point,null);
  assert.throws(()=>{ a.files.ru.rows=2; },TypeError);
  assert.throws(()=>{ norm.head=12; },TypeError);
  assert.equal(data.load(data.path),a);
});

test('byte and manifest locks are checked despite a cached clean generation', t => {
  const data = fixture(t);
  const first = data.load(data.path);
  writeFileSync(join(data.path,'fr.jsonl'),'{}\n');
  assert.throws(()=>data.load(data.path), /Shard SHA-256 mismatch: fr/);
  data.flush();
  assert.equal(data.load(data.path),first);
  data.manifest.sources.find(s=>s.id===currentRNC).id=oldRNC;
  data.flush();
  assert.throws(()=>data.load(data.path), /Unexpected\/duplicate source/);
  data.manifest.sources=structuredClone(sources);
  data.manifest.sources.find(s=>s.id===currentRNC).category='web';
  data.flush();
  assert.throws(()=>data.load(data.path), /Source metadata\/sha drift/);
  data.manifest.sources=structuredClone(sources);
  data.manifest.sources[0].sha256='0'.repeat(64);
  data.flush();
  assert.throws(()=>data.load(data.path), /Source metadata\/sha drift/);
});

test('recertifying bad shard hashes cannot hide semantic or roster drift', t => {
  const data = fixture(t);
  let row=data.rows.get('ru')[0];
  const clean=structuredClone(row);
  row.ipm[1]=0; data.flush();
  assert.throws(()=>data.load(data.path), /Weighted IPM contract mismatch/);
  row.ipm=clean.ipm;
  row.F[0]+=0.01; data.flush();
  assert.throws(()=>data.load(data.path), /Frequency F contract mismatch/);
  row.F=clean.F;
  row.sources[0].point=123; data.flush();
  assert.throws(()=>data.load(data.path), /Invalid interval\/point/);
  row.sources[0].point=clean.sources[0].point;
  row.sources[1].id=row.sources[0].id; data.flush();
  assert.throws(()=>data.load(data.path), /Unexpected\/duplicate per-lexeme source/);
  row.sources=structuredClone(clean.sources);
  row.word='подмена'; data.flush();
  assert.throws(()=>data.load(data.path), /Lexeme identity inventory drift/);
  row.word=clean.word;
  row.P[0]=1; data.flush();
  assert.throws(()=>data.load(data.path), /must not invent A or P/);
});

test('a replaced clean generation invalidates cache without mutating an existing snapshot', t => {
  const data = fixture(t);
  const cached=data.load(data.path);
  data.rows.get('ru')[0].sources.find(s=>s.id===currentRNC).head=321;
  data.flush();
  const next=data.load(data.path);
  assert.notEqual(cached,next);
  assert.notEqual(next.profileSha256,cached.profileSha256);
  assert.equal(cached.get('ru',firstId).sources.find(s=>s.id===currentRNC).head,100);
  assert.equal(next.get('ru',firstId).sources.find(s=>s.id===currentRNC).head,321);
});

test('CLI fails closed for an unapproved/incomplete real profile', t => {
  const data=fixture(t);
  const p=spawnSync(process.execPath,[file,data.path],{encoding:'utf8'});
  assert.equal(p.status,1);
  assert.equal(p.stdout,'');
  assert.match(p.stderr,/Experimental IPM index:/);
});

test('optional integration: run the real CLI and read all 56,650 pairs', {
  skip: !process.env.INTERAL_EXPERIMENTAL_IPM_INDEX,
}, () => {
  const path=process.env.INTERAL_EXPERIMENTAL_IPM_INDEX;
  const manifest=loadIndex(path);
  const p=spawnSync(process.execPath,[file,path,'ru','et11:lexeme:10012','ректификация'],{encoding:'utf8'});
  assert.equal(p.status,0,p.stderr);
  assert.equal(manifest.lexemes,14_440);
  assert.equal(manifest.sourcePairs,56_650);
  const output=JSON.parse(p.stdout);
  assert.equal(output.profileSha256,manifest.profileSha256);
  assert.deepEqual(output.row,manifest.get('ru','et11:lexeme:10012','ректификация'));
  assert.ok(output.row.sources.some(s=>s.id===currentRNC));
  const book = row => row.sources.find(s => s.id.startsWith('fr/lexique383.'));
  const head = book(manifest.get('fr', 'et11:lexeme:10195', 'salvation'));
  assert.equal(head.status, 'lexique383_explicit_published_head_zero');
  assert.equal(head.point, 0);
  assert.equal(head.head, 0);
  const missing = book(manifest.get('fr', 'et11:lexeme:10149', 'dessalement'));
  assert.equal(missing.hi, null);
  assert.equal(missing.point, null);
  assert.equal(book(manifest.get('fr', 'et11:lexeme:13173', 'cardiopulmonaire')).point, null);
});

test('authoritative RNC head data reject mutated rows and whole-head lexical points', t => {
  const data = fixture(t,true);
  const a=data.load(data.path);
  const row = data.rows.get('ru')[0];
  const norm = row.sources.find(s=>s.id===currentRNC);
  assert.equal(norm.head,0.234636);
  norm.head=99; data.flush();
  assert.throws(()=>data.load(data.path),/RNC evidence head mismatch/);
  norm.head=0.234636; norm.point=norm.head; data.flush();
  assert.throws(()=>data.load(data.path),/RNC head value is not a lexical point/);
  norm.point=null; data.flush();
  assert.equal(data.load(data.path),a);
  writeFileSync(join(data.path,currentRNC),'{}');
  assert.throws(()=>data.load(data.path),/RNC evidence SHA-256 mismatch/);
});
