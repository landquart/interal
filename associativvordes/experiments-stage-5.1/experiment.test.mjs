import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {atomic,candidateRows,score,compare} from './experiment.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
const rows=candidateRows(read('../experimental-stage-3.2/reviewed-cases.json'),read('../national-correspondence-stage-4.4/documentary-annotations.json'));
test('real development frame, exact known totals and no heldout split',()=>{
  assert.equal(rows.length,93);
  for(const [method,hit,negative,total] of [['literal_contains',44,15,62],['folded_contains',44,16,63],['folded_prefix',42,16,61]]){
    const s=score(rows,method,'candidate');
    assert.equal(s.knownPositive,54);assert.equal(s.knownNegative,34);assert.equal(s.unknownReference,5);
    assert.equal(s.positiveHits,hit);assert.equal(s.negativeCandidates,negative);assert.equal(s.candidates,total);
    assert.equal(s.precision,undefined);
  }
});
test('orthographic changes do not become membership proofs; regressions scoped',()=>{
  const accent=compare(rows,'literal_contains','folded_contains','candidate');
  assert.deepEqual(accent.newNegativeCandidates,['et32:case:047']);
  assert.equal(accent.decision,'reject_as_standalone');
  const prefix=compare(rows,'folded_contains','folded_prefix','candidate');
  assert.deepEqual(prefix.lost,['et32:case:012','et32:case:013']);assert.equal(prefix.decision,'block');
  assert.equal(prefix.byLanguage.length,6);
});
test('atomic resume, changed result and corrupt checkpoint are rejected',()=>{
  const dir=mkdtempSync(join(tmpdir(),'interal51-'));
  try{
    const path=join(dir,'receipt.json');atomic(path,{a:1});atomic(path,{a:1});
    assert.throws(()=>atomic(path,{a:2}));assert.deepEqual(JSON.parse(readFileSync(path)),{a:1});
    writeFileSync(path,'corrupt');assert.throws(()=>atomic(path,{a:1}));
  }finally{rmSync(dir,{recursive:true,force:true});}
});
test('explicit rejection and abstention are different diagnostic outcomes',()=>{
  const r={...rows[0],reference:'rejected',predictions:{before:'negative',after:'unknown'}};
  assert.equal(score([r],'after','decision').explicitTN,0);
  assert.equal(compare([r],'before','after','decision').decision,'block');
});

import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
test('reference adapter sees only label-free observations and never emits membership',()=>{
  const queries=rows.map(r=>({id:r.id,element:r.form,observe:[r.lemma]}));
  const adapter=fileURLToPath(new URL('./finite-carrier-adapter.mjs',import.meta.url));
  for(const method of ['literal_contains','folded_contains','folded_prefix']){
    const result=JSON.parse(execFileSync(process.execPath,[adapter],{
      input:JSON.stringify({workload:{queries},configuration:{method}}),encoding:'utf8'}));
    assert.deepEqual(result.scoped_predictions,[]);
    assert.equal(result.capabilities.membership,false);
    assert.deepEqual(result.queries.map(q=>q.candidates.length>0),rows.map(r=>r.predictions[method]==='positive'));
  }
});
