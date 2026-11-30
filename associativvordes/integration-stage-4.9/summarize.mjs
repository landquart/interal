import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

const [directory, evaluationPath] = process.argv.slice(2);
const json = async name => JSON.parse(await readFile(name, 'utf8'));
const [index, audit, evaluation] = await Promise.all([
  json(join(directory, 'experimental-index.json')).then(row => row.payload),
  json(join(directory, 'audit.json')), json(evaluationPath)
]);
const heads = index.working.map(row => ({
  scope: row.scope, head: row.lexicalHead, confidence: row.frequency.status, frequency: row.frequency.interval,
  observations: row.frequency.evidence.map(item => ({ source: item.sourceId, rank: item.rank, ipm: item.ipm }))
}));
const routes = Object.fromEntries([...new Set(index.plans.map(row => row.kind))].sort().map(kind =>
  [kind, { planned: index.plans.filter(row => row.kind === kind).length, registered: index.plans.filter(row => row.kind === kind && row.familyId).length }]));
const regressionCount = Object.fromEntries(Object.entries(evaluation.regressions).map(([name, value]) => [name, value.length]));
console.log(JSON.stringify({ indexFingerprint: index.fingerprint, audit, routes, sourceCount: index.corpusReceipts.length,
  verifiedSources: index.corpusReceipts.filter(row => row.availability === 'verified').length,
  baseline: evaluation.source, evaluation: {
    overall: evaluation.overall, correspondenceControls: evaluation.correspondenceControls,
    documentaryModelControls: evaluation.documentaryModelControls, calculationOracle: evaluation.calculationOracle,
    discovery: evaluation.discovery, regressionCount, limitations: evaluation.limitations
  }, heads }, null, 2));
