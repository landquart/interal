import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeFrequencyData} from '../associativvordes/js/frequency-loader.js';
test('ranked lemmas may spell frequency metadata names',()=>{
 const data=normalizeFrequencyData({283:{word:381.990378},4355:{frequency:9.494126},124384:{freq:0.02431},290065:{ipm:0.00561}});
 assert.deepEqual([...data],[['word',381.990378],['frequency',9.494126],['freq',0.02431],['ipm',0.00561]]);
 assert.equal(normalizeFrequencyData({a:{word:'lemma',ipm:1}}).get('lemma'),1);
});
