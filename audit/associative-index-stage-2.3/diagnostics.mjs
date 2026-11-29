// Diagnostic probes only. Synthetic transport/graph inputs are not linguistic data.
import assert from 'node:assert/strict';
import { readFile, writeFile, mkdtemp, rm, mkdir } from 'node:fs/promises';
import { join, resolve, dirname } from 'node:path';
import { tmpdir } from 'node:os';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { stableLemmaId } from '../../scripts/lib/associative-family-graph.mjs';
import { buildSearchForm } from '../../associativvordes/js/search-normalizer.js';
import { FamilyIndexLoader } from '../../associativvordes/js/family-index-loader.js';
import { findRootMatch, fuzzyIncludesRoot } from '../../associativvordes/js/root-matcher.js';
import { normalizeFrequencyData, meanNonZero, ipmToScore, getFrequencyProfile, clearFrequencyCacheForTests } from '../../associativvordes/js/frequency-loader.js';
import { calculateAssociationScore, calculateFinalScore } from '../../associativvordes/js/association-analyzer.js';
import { lexicalModelDescriptor, selectHighestFrequencyPerModel } from '../../associativvordes/js/candidate-model-family.js';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const report = {schema:1,baseline:'e924caed1e6944ef286ecb15d41b916214033267', scope:'diagnostic controls and synthetic fixtures, no estimation of population accuracy', probes:{}};
const put = (id, value) => {report.probes[id]=value;};
const lang = ['en','de','fr','es','it','ru'];
const temp = await mkdtemp(join(tmpdir(),'interal-audit23-'));
const builder = join(root,'scripts/build-associative-exhaustive-family-index.mjs');
const instrument = join(root,'scripts/.audit23-probe-'+process.pid+'.mjs');
try {
  const original=await readFile(builder,'utf8');
  report.builder_sha256=createHash('sha256').update(original).digest('hex');
  // Byte-identical function bodies; append exports only to an ephemeral sibling.
  await writeFile(instrument,original+'\nexport { etymonKeys, scanEtymologies, writeAssignments };\n');
  const {etymonKeys,scanEtymologies,buildFamilies,writeAssignments,etymologyPairs}=await import(pathToFileURL(instrument));
  const pairs=[['en','son','son'],['de','Bank','bank'],['fr','pêche','péché'],['es','sí','si'],['it','pesca','pesca'],['ru','лук','лук']];
  const identities=pairs.map(([l,a,b])=>({language:l,forms:[a,b],ids:[stableLemmaId(l,a),stableLemmaId(l,b)],search:[buildSearchForm(a),buildSearchForm(b)]}));
  assert.equal(identities.filter(x=>x.ids[0]===x.ids[1]).length,4);
  assert.ok(identities.every(x=>x.search[0]===x.search[1]));
  put('D01_identity',{kind:'lexical controls from source audit, plus orthographic controls',rows:identities,interpretation:'search equality is not lexical identity; same-form distinct source records cannot be separated by legacy ID'});
  const a=etymonKeys('la','regiō'), b=etymonKeys('la','rēgia');
  const overlap=a.filter(x=>b.includes(x));assert.ok(overlap.includes('la:regi'));
  put('D02_etymon',{a,b,overlap,without_stripping:a.slice(0,1).filter(x=>b.slice(0,1).includes(x))});
  // One independently supported word per language in a controlled graph, plus a
  // second unrelated fixture sharing an extracted component. The fixture tests
  // data flow, not whether these invented spellings exist.
  const comp=(r)=>({root:r,surface:r,confidence:0.9,evidence:[{type:'morphological_parse',source:'fixture',path:[r],confidence:0.9}]});
  const words={en:new Map([['zefalpha',{components:[comp('zefx')]}],['zefbeta',{components:[comp('zefx')]}]]),fr:new Map([['zefgamma',{components:[comp('zefy')]}]])};
  const supports={en:new Map([['zefx',2]]),fr:new Map([['zefy',1]])};
  const source=(l,w,t)=>({lang_code:l,word:w,etymology_templates:[{name:'bor',args:{1:l,2:'la',3:t}}]});
  const input=[source('en','zefalpha','zefanchor'),source('fr','zefgamma','zefanchor')];
  const gzip=join(temp,'dict.gz');await writeFile(gzip,gzipSync(input.map(x=>JSON.stringify(x)).join('\n')+'\n'));
  const scanned=await scanEtymologies(gzip,words,['en','fr']);
  const built=buildFamilies(scanned.nonProto,scanned.proto,supports);
  const family=[...built.families.values()].find(x=>x.etymon_keys.includes('la:zefanchor'));
  assert.ok(family);assert.equal(family.relation_evidence.length,2);
  const candidateRoot=join(temp,'candidates'); await mkdir(candidateRoot);
  const manifest={languages:{}};
  for(const l of ['en','fr']){
    manifest.languages[l]={shards:[{file:l+'.json'}]};
    await writeFile(join(candidateRoot,l+'.json'),JSON.stringify([...words[l].keys()].map(word=>({word,normalized:word,search_form:word,rank:1,frequency_score:1,category_breakdown:{},sources:[]}))));
  }
  const outputRoot=join(temp,'out');
  const assigned=await writeAssignments({candidateRoot,manifest,languages:['en','fr'],outputRoot,wordRoots:words,nodeToFamilies:built.nodeToFamilies,families:built.families,controls:{}});
  const {gunzipSync}=await import('node:zlib');
  const en=gunzipSync(await readFile(join(outputRoot,'assignments/en.jsonl.gz'))).toString().trim().split('\n').map(JSON.parse);
  const leaked=en.find(x=>x.word==='zefbeta');
  assert.ok(leaked.family_ids.includes(family.id));
  const explicitlySupported=new Set(input.filter(x=>x.lang_code==='en').map(x=>x.word));
  const scoped=en.filter(x=>explicitlySupported.has(x.word)&&x.family_ids.includes(family.id));
  put('D03_component_cascade',{kind:'synthetic causality fixture',source_rows:input.length,english_members:en.map(x=>({word:x.word,family_ids:x.family_ids})),evidence_words:family.relation_evidence.map(x=>x.word),component_members:assigned.actualLanguageSupport.get(family.id),individually_scoped_en_count:scoped.length,unsupported_transfer_count:1});
  const oldShape={lang_code:'ru',word:'лук',etymology_links:[{word:'лук'}],etymology_texts:['fixture text']};
  assert.equal(etymologyPairs(oldShape).relations.length,0);
  put('D04_source_schema',{kind:'synthetic field-shape control',legacy_template_count:etymologyPairs(input[0]).relations.length,alternate_schema_count:etymologyPairs(oldShape).relations.length,unknown_not_negative:true});
  // Actual loader with in-memory transport. Distinct paths same lemma ID.
  const member={word:'zefalpha',lemma_id:'fixture-id',components:[],corpus_quality:{status:'accepted'}};
  const loader=new FamilyIndexLoader();
  loader.resolveAlias=async()=>['A','B'];loader.family=async id=>({id,verified:false,source:'fixture',canonical:id});
  loader.members=async()=>[member];
  const forward=await loader.candidateEntries('zef','en');
  loader.resolveAlias=async()=>['B','A'];
  const reverse=await loader.candidateEntries('zef','en');
  assert.equal(forward.length,1);assert.equal(reverse.length,1);assert.notEqual(forward[0].family_id,reverse[0].family_id);
  put('D05_path_dedup_order',{kind:'synthetic transport fixture, actual loader',raw_paths:2,returned:forward.length,forward:forward[0].family_id,reverse:reverse[0].family_id,all_paths_retained:2});
  loader.resolveAlias=async()=>['A','B'];
  loader.family=async id=>({id,verified:false,runtime_curated:id==='A',source:'fixture',canonical:id});
  loader.members=async id=>id==='A'?[{...member,components:[{evidence:[{type:'manual_override'}]}]}]:[{...member,lemma_id:'other-id',word:'zefbeta'}];
  const curated=await loader.candidateEntries('zef','en');assert.equal(curated.length,1);assert.equal(curated[0].family_id,'A');
  put('D06_curated_short_circuit',{raw_distinct_lemma_ids:2,returned:curated.map(x=>x.lemma_id),scope:'fixture'});
  const freqs=[{word:'Bank',ipm:2},{word:'bank',ipm:11}];
  const fwd=normalizeFrequencyData(freqs).get('bank'), rev=normalizeFrequencyData([...freqs].reverse()).get('bank');
  assert.equal(fwd,11);assert.equal(rev,2);
  put('D07_frequency_order',{kind:'synthetic IPM fixture',forward:fwd,reverse:rev,correct_policy:'retain both source observations; do not infer sense frequencies',mean_complete_zero:meanNonZero([12,0]),mean_unknown:meanNonZero([12,null]),F_complete:ipmToScore(6)});
  const fetchOriginal=globalThis.fetch;
  try {
    clearFrequencyCacheForTests();
    globalThis.fetch=async()=>new Response(JSON.stringify([{word:'peche',ipm:12}]),{status:200});
    const accented=await getFrequencyProfile('fr','pêche',{basePath:'/fixture-diacritic'});
    const literal=await getFrequencyProfile('fr','peche',{basePath:'/fixture-diacritic'});
    assert.equal(accented.frequency_score,literal.frequency_score);assert.ok(accented.frequency_score>0);
    clearFrequencyCacheForTests();
    globalThis.fetch=async()=>new Response('',{status:503});
    const unavailable=await getFrequencyProfile('fr','pêche',{basePath:'/fixture-unavailable'});
    assert.equal(unavailable.frequency_score,null);assert.equal(unavailable.frequency_interval.min,0);
    put('D08_frequency_fallback',{kind:'synthetic corpus and transport fixture',accented_F:accented.frequency_score,literal_F:literal.frequency_score,missing_F:unavailable.frequency_score,missing_interval:unavailable.frequency_interval});
  } finally {globalThis.fetch=fetchOriginal;clearFrequencyCacheForTests();}
  const matched=findRootMatch('reglement','regul','fr');
  assert.equal(matched,null);assert.equal(fuzzyIncludesRoot('reglement','regul'),false);
  put('D09_search',{kind:'documented control 2.2, flagged development family',exact_match:matched,fuzzy_enabled_result:fuzzyIncludesRoot('reglement','regul'),attested_variant_match:!!findRootMatch('reglement','regl','fr'),interpretation:'candidate discovery only; attested variant is not blanket membership'});
  const wordsByLanguage={en:['regulation','regulationism','animation','animator'],de:['Regulierung','Regulierungen'],fr:['règlement','réglementation'],es:['reglamento','reglamentar','reglamentación'],it:['regolazione','regolamentazione'],ru:['регулятор','регуляторы']};
  const keys=Object.fromEntries(lang.map(l=>[l,wordsByLanguage[l].map(word=>{const target=l==='en'&&word.startsWith('anim')?'anim':l==='es'||l==='fr'?'regl':l==='it'?'regol':'regul';return {word,target,key:lexicalModelDescriptor({word},target,l).key};})]));
  assert.equal(keys.en[0].key,keys.en[1].key);assert.notEqual(keys.en[2].key,keys.en[3].key);assert.notEqual(keys.ru[0].key,keys.ru[1].key);
  put('D10_models',{kind:'development controls 2.2',keys});
  const pool=[{word:'regulation',frequency_score:1,fixture_membership:'confirmed'},{word:'regulationism',frequency_score:99,fixture_membership:'unreviewed'}];
  const pre=selectHighestFrequencyPerModel(pool,'regul','en'), post=selectHighestFrequencyPerModel(pool.filter(x=>x.fixture_membership==='confirmed'),'regul','en');
  assert.equal(pre.candidates.length,1);assert.equal(pre.candidates[0].word,'regulationism');assert.equal(post.candidates[0].word,'regulation');
  put('D11_rep_before_confirmation',{kind:'synthetic F/decision fixture on documented model',before:pre.candidates.map(x=>x.word),after:post.candidates.map(x=>x.word),dropped:pre.dropped.map(x=>x.word)});
  const numeric=[{directness:75,field_relatedness:100,domain_shift:25,frequency_score:60},{directness:75,field_relatedness:0,domain_shift:100,frequency_score:60}].map(x=>{const A=calculateAssociationScore(x);return {...x,A,P:calculateFinalScore({...x,association_score:A}),reference_A:75,reference_P:45};});
  assert.ok(numeric.every(x=>Math.abs(x.P-x.reference_P)>1));assert.notEqual(numeric[1].A,numeric[1].reference_A);
  put('D12_numeric',{kind:'methodology controls from audit 2.1',rows:numeric});
  // The documented policy forbids distant/proto/compound evidence from
  // becoming equivalence: check a working component worth retaining.
  const compRel=etymologyPairs({etymology_templates:[{name:'compound',args:{1:'en',2:'alpha',3:'beta'}}]}).relations;
  assert.ok(compRel.length===2&&compRel.every(x=>!x.mergeAllowed));
  put('D13_negative_guard',{kind:'synthetic relation policy fixture',relations:compRel});
  const json=JSON.stringify(report,null,2)+'\n';
  if(process.argv[2])await writeFile(process.argv[2],json);
  console.log(json);
} finally { await rm(instrument,{force:true}); await rm(temp,{recursive:true,force:true}); }
