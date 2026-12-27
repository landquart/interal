import fs from 'node:fs';import vm from 'node:vm';
import {graphemes,internationalismFormPasses} from './r21-method.local.mjs';
const src=fs.readFileSync('r21-internationalismes.local.js','utf8');
const parts=['levenshtein','translitRu','normalizeLatin','formDistance'].map(n=>src.split('\n').find(x=>x.startsWith('function '+n+'(')));
if(parts.some(x=>!x))throw Error('Missing production calculator function');
const ctx={graphemes};vm.createContext(ctx);vm.runInContext(parts.join('\n'),ctx);
const data=JSON.parse(fs.readFileSync(process.argv[2]||'r21-routes.json'));
let tests=0;for(const s of Object.values(data.target_reviews)){
  const a=s.adjudication;if(!a?.reference_form_not_normative_spelling)continue;
  for(const [l,v] of Object.entries(a.all_languages)){
    const c=a.reference_form_not_normative_spelling, d=ctx.formDistance(c,v.form),n=Math.max(ctx.normalizeLatin(c).length,ctx.normalizeLatin(v.form).length),
    passed=internationalismFormPasses(ctx.normalizeLatin(c),ctx.normalizeLatin(v.form),d);
    if(v.D!==d||v.L!==n||v.passed!==passed)throw Error(JSON.stringify([l,c,v,d,n,passed]));tests++;
  }
}
if(tests!==54)throw Error('expected 9 × 6');
console.log(tests,'language-form distances, lengths and pass decisions match the pinned project JS');
