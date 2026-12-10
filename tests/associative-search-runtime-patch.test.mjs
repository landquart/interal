import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { promisify } from 'node:util';
import { runInNewContext } from 'node:vm';
import { finiteNumberOrNull } from '../shared/finite-number.mjs';
import { patchAssociativeSearchRuntime } from '../scripts/patch-associative-search-runtime.mjs';

const execFileAsync = promisify(execFile);
const tempRoot = '.tmp/associative-runtime-patch';
const tempFile = `${tempRoot}/script.mjs`;
const runtimeMarker = '// Static associative search runtime v2';
await rm(tempRoot, { recursive: true, force: true });
await mkdir(tempRoot, { recursive: true });

try {
  const source = await readFile('associativvordes/script.js', 'utf8');
  const sourceWasAlreadyPatched = source.includes(runtimeMarker);
  const patched = patchAssociativeSearchRuntime(source);

  if (sourceWasAlreadyPatched) {
    assert.equal(patched, source, 'published patched runtime must remain unchanged');
  } else {
    assert.notEqual(patched, source, 'runtime migration must modify the unpatched source');
  }

  assert.ok(patched.includes(runtimeMarker));
  assert.ok(patched.includes('const SEARCH_RESULTS_PAGE_SIZE = 100'));
  assert.ok(patched.includes('runAssociativeCalculation'), 'published runtime uses the unified production runner');
  assert.ok(patched.includes("analysisStatus: 'pending'"));
  assert.ok(patched.includes('candidateFinalizer'), 'production adapter supplies final model grouping to the unified runner');
  assert.ok(patched.includes('window.showMoreCandidates = showMoreCandidates'));
  // Evaluate the actual published error handler, not a duplicated conversion.
  const start = patched.indexOf('    function failedAnalysis(');
  const end = patched.indexOf('\n    }', start);
  assert.ok(start >= 0 && end > start, 'error handler must exist');
  const handler = patched.slice(start, end + '\n    }'.length);
  const failedAnalysis = runInNewContext(handler + '\nfailedAnalysis', {
    finiteOrNull: finiteNumberOrNull, state: { targetMeaning: 'test' }
  });
  const interval = { min: 1, max: 20 };
  for (const [value, expected] of [[null,null],[undefined,null],['',null],['  ',null],[false,null],[NaN,null],[Infinity,null],[0,0],['0',0],[2.5,2.5],['2.5',2.5]]) {
    const item = { word: 'test', frequency_score: value, frequency_interval: interval };
    const result = failedAnalysis('en', item, new Error('test failure'));
    assert.equal(result.frequency_score, expected);
    assert.equal(result.frequency_interval, interval);
    assert.equal(result.final_score, null);
    assert.equal(result.selected, false);
    assert.equal(result.analysis.status, 'error');
  }
  assert.ok(patched.includes("import { finiteNumberOrNull as finiteOrNull } from '../shared/finite-number.mjs';"));
  assert.ok(patched.includes('const analysisButton ='));
  assert.equal(patchAssociativeSearchRuntime(patched), patched, 'runtime migration is idempotent');

  await writeFile(tempFile, patched);
  await execFileAsync(process.execPath, ['--check', tempFile]);
  console.log('Associative search runtime patch tests passed.');
} finally {
  await rm(tempRoot, { recursive: true, force: true });
}
