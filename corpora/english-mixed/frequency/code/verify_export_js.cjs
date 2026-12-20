// Reproducible runtime smoke test for the published single-category Interal JSON.
// This does not install the candidate on the website or replace its production data.
const fs = require('node:fs');
const crypto = require('node:crypto');
const name = process.argv[2];
if (!name) throw Error('usage: node verify_export_js.cjs english_mixed.lemma.cleaned_ipm6.json');
const raw = fs.readFileSync(name);
const obj = JSON.parse(raw.toString('utf8'));
if (Array.isArray(obj) || obj === null || typeof obj !== 'object') throw Error('Expected ranking object');
const seen = new Set();
let i = 0;
let last = Number.POSITIVE_INFINITY;
for (const [rank, value] of Object.entries(obj)) {
  if (rank !== String(++i) || !value || Array.isArray(value) || typeof value !== 'object') throw Error('Rank mismatch: '+rank);
  const row = Object.entries(value);
  if (row.length !== 1) throw Error('Rank cardinality: '+rank);
  const [lemma, ipm] = row[0];
  if (seen.has(lemma) || typeof ipm !== 'number' || !Number.isFinite(ipm) || ipm <= 0 || ipm > last) throw Error('Invalid candidate row: '+rank);
  seen.add(lemma);
  last = ipm;
}
for (const l of ['the','be','have','read','work','government','language']) if (!seen.has(l)) throw Error('Missing known entry: '+l);
console.log(JSON.stringify({rank_json_loads_in_node:true, node:process.version, entries:i, distinct_lemmas:seen.size, positive_and_sorted_ipm:true,
  file_sha256:crypto.createHash('sha256').update(raw).digest('hex'), production_installation_not_performed:true}));
