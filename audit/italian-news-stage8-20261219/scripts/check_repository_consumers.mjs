#!/usr/bin/env node
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve, basename } from 'node:path';
import { pathToFileURL } from 'node:url';

// Run against the exact untouched Interal modules from a pinned main snapshot. The registry copy is only modified in this process, never written to disk.
const [rootArg, jsonArg, tsvArg, reportArg] = process.argv.slice(2);
assert.ok(rootArg && jsonArg && tsvArg, 'usage: check_repository_consumers.mjs REPO JSON FULL_TSV [REPORT]');
const root = resolve(rootArg);
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const url = (p) => pathToFileURL(resolve(root,p)).href;
const paths = [
  'associativvordes/js/frequency-loader.js', 'associativvordes/js/config-frequency-sources.js',
  'scripts/lib/frequency-record-stream.mjs', 'scripts/lib/associative-index-core.mjs'
];
const mods = await Promise.all(paths.map(p=>import(url(p))));
const [{normalizeFrequencyData, normalizeWord, getFrequencyProfile}, {LANGUAGE_SOURCES}, {streamFrequencyRecords}, {normalizeLemma, buildSearchForm, isUsableSearchForm}] = mods;
const jsonBytes = await readFile(jsonArg);const ranked = JSON.parse(jsonBytes.toString('utf8'));
const tsv = (await readFile(tsvArg,'utf8')).trimEnd().split('\n');
const header = tsv.shift().split('\t');assert.equal(header[0],'lemma');const ipmColumn = header.indexOf('total_ipm');assert.equal(ipmColumn,9);
const sorted = tsv.map((line,i)=>{const a=line.split('\t');return { rank:i+1, lemma:a[0], ipm:Number(a[ipmColumn]) };});
assert.equal(sorted.length,44309);
for (const x of sorted) {assert.deepEqual(ranked[String(x.rank)],{[x.lemma]:x.ipm});assert.equal(normalizeWord(x.lemma),x.lemma);}
assert.equal(Object.keys(ranked).length,sorted.length);
const actualBrowserMap=normalizeFrequencyData(ranked);
assert.equal(actualBrowserMap.size,sorted.length);
for(const r of sorted) assert.equal(actualBrowserMap.get(r.lemma),r.ipm,`browser loader changed ${r.lemma}`);
const seenImport=[];
for await(const r of streamFrequencyRecords({filePath:jsonArg,sourceId:'normative/italian_news_experimental',format:'ranked-word-ipm-object'})) seenImport.push(r);
const accepted=sorted.filter(x=>isUsableSearchForm(buildSearchForm(x.lemma)));
const droppedBySearch=sorted.filter(x=>!isUsableSearchForm(buildSearchForm(x.lemma))).map(x=>x.lemma);
assert.equal(seenImport.length,accepted.length);
for (const [i,r] of seenImport.entries()) {
  const x = accepted[i];assert.equal(r.rank,x.rank);assert.equal(r.ipm,x.ipm);assert.equal(r.original,x.lemma);
  assert.equal(r.normalized,normalizeLemma(x.lemma));assert.equal(r.frequency_lookup_key,normalizeLemma(x.lemma));
}
const registryBefore=JSON.stringify(LANGUAGE_SOURCES);assert.ok(!registryBefore.includes(basename(jsonArg)));
const old=LANGUAGE_SOURCES.it;const originalFetch=globalThis.fetch;const fetched=[];
let prof; let unknown; let activeAccent;
try {
  LANGUAGE_SOURCES.it={subtitles:[],normative:[{file:basename(jsonArg),complete:false}],web:[],mixed:[]};
  const expected='memory://interal-stage8/it/'+encodeURIComponent(basename(jsonArg));
  globalThis.fetch=async (u,opt)=>{assert.equal(String(u),expected);assert.ok(opt.signal);fetched.push(String(u));return new Response(jsonBytes,{status:200,headers:{'Content-Type':'application/json'}});};
  prof=await getFrequencyProfile('it',sorted[0].lemma,{basePath:'memory://interal-stage8'});
  const accent=sorted.find(r=>/[àèéìòù]/u.test(r.lemma));assert.ok(accent);
  activeAccent=await getFrequencyProfile('IT','  '+accent.lemma.normalize('NFD').toUpperCase()+' ',{basePath:'memory://interal-stage8'});
  unknown=await getFrequencyProfile('it','nonpresenteinteralstage822119',{basePath:'memory://interal-stage8'});
  assert.deepEqual(prof.category_breakdown.normative.ipm_values,[sorted[0].ipm]);
  assert.deepEqual(activeAccent.category_breakdown.normative.ipm_values,[accent.ipm]);
  assert.deepEqual(unknown.category_breakdown.normative.ipm_values,[null]);
  assert.deepEqual(unknown.category_breakdown.normative.ipm_intervals,[{min:0,max:null}]);
  assert.equal(fetched.length,1);
} finally { LANGUAGE_SOURCES.it=old;globalThis.fetch=originalFetch; }
assert.equal(JSON.stringify(LANGUAGE_SOURCES),registryBefore);
const sha={};for(const p of paths) sha[p]=hash(await readFile(resolve(root,p)));
const report={base_commit:'3470c066dd3809b85f80832c31416afded5532f0',node:process.version,main_consumer_module_SHA256:sha,ranked_JSON_sha256:hash(jsonBytes),count_full_browser_map_roundtrip:actualBrowserMap.size,count_stream_rank_and_frequency_roundtrip:seenImport.length,stream_search_filter_excluded_by_existing_contract:droppedBySearch,active_config_unchanged:true,all_data_loaded_in_memory_no_external_request:true,accent_normalization_check:true,unknown_prefix_does_not_assert_zero_in_isolated_profile:true,isolated_fetch_calls:fetched.length};
const lines=JSON.stringify(report,null,2)+'\n';if(reportArg)await writeFile(reportArg,lines,{flag:'wx',encoding:'utf8'});process.stdout.write(lines);
