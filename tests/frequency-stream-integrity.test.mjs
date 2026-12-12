import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {streamFrequencyRecords} from '../scripts/lib/frequency-record-stream.mjs';
import {extractFrequencyRecords} from '../scripts/lib/associative-index-core.mjs';
import {normalizeFrequencyData} from '../associativvordes/js/frequency-loader.js';
const directory=await mkdtemp(join(tmpdir(),'frequency-stream-integrity-'));
const p=join(directory,'rows.json');
try {
const s=async(str,format='ranked-word-ipm-object',maxRecords)=> {
 await writeFile(p,str);
 const rows=[];
 for await(const row of streamFrequencyRecords({filePath:p,format,maxRecords})) rows.push([row.normalized,row.ipm]);
 return rows;
};
for (const fixture of ['{"1":{"known":0.000001}', '{"1":{"known":0.000001}}junk', '{"1":{"known":0.000001},}', '{,"1":{"known":0.000001}}', '{"1":{"known":0.000001} "2":{"second":0}}', '["zero",]', '']) {
  assert.throws(()=>JSON.parse(fixture));
  await assert.rejects(s(fixture,fixture.startsWith('[')?'legacy-json':undefined), /JSON|[Tt]runcat|[Cc]los|[Dd]elimit|[Ee]xpected|[Tt]railing/,fixture);
}
const valid='{"1":{"known":0.000001},"2":{"second":0}} \t\r\n';
assert.deepEqual(await s(valid),[['known',0.000001],['second',0]]);
assert.deepEqual(await s(valid,'ranked-word-ipm-object',1),[['known',0.000001]]);
assert.deepEqual(await s('{"1":{"known":0.000001}','ranked-word-ipm-object',1),[['known',0.000001]]);
// Force UTF-8/escaping/source delimiter reads across stream chunks.
const l='["'+'a'.repeat(65520)+'\\n",{ "word": "sécante", "ipm": 0.000001 }]';
assert.deepEqual(await s(l,'legacy-json'),[['sécante',0.000001]]);
const legacy=JSON.stringify([{word:'boolean',ipm:false},{word:'blank',ipm:' '},{word:'array',ipm:[]},{word:'zero',ipm:0},{word:'small',ipm:'0.000001'}]);
const expected=[['zero',0],['small',0.000001]];
assert.deepEqual([...normalizeFrequencyData(JSON.parse(legacy))],expected);
assert.deepEqual(extractFrequencyRecords(JSON.parse(legacy)).map(r=>[r.normalized,r.ipm]),expected);
assert.deepEqual(await s(legacy,'legacy-json'),expected);
console.log('Stream integrity, chunk parsing, unknown values and IPM precision verified');

} finally { await rm(directory,{recursive:true}); }
