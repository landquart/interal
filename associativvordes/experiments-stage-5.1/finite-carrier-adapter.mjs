// A label-free finite-carrier diagnostic for the 3.4 adapter protocol.
// It scans only the supplied observed spellings; never claims open coverage.
import {readFileSync} from 'node:fs';
const {workload,configuration}=JSON.parse(readFileSync(0,'utf8'));
const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const norm=s=>s.normalize('NFC').toLowerCase();
const methods={literal_contains:(a,b)=>norm(b).includes(norm(a)),
  folded_contains:(a,b)=>fold(b).includes(fold(a)),
  folded_prefix:(a,b)=>fold(b).startsWith(fold(a))};
const match=methods[configuration.method];
if(!match)throw Error('unknown finite diagnostic method');
const queries=workload.queries.map(q=>({id:q.id,status:'incomplete',
  candidates:q.observe.filter(w=>match(q.element,w)).map(word=>({word,channel:configuration.method})),
  diagnostics:{scope:'supplied finite observations only',openVocabularyExhausted:false}}));
console.log(JSON.stringify({queries,scoped_predictions:[],
  capabilities:{candidate_carrier:true,membership:false,frequency_literal:false,arithmetic:false}}));
