import { stable } from '../lexical-identity-stage-4.2/identity.mjs';
import { loadSource } from '../frequency-stage-4.7/sources.mjs';

export async function discoverModels({ classifier, bindings, proposals, sourceLock, directory, sourceLoader = loadSource, documentaryProposals = [] }) {
  const dedup = new Map();
  const add = (elementId, language, lemma) => {
    const key = stable([elementId, language, lemma]);
    if (!dedup.has(key)) dedup.set(key, { elementId, language, lemma, routes: [], observations: [], channels: [] });
    return dedup.get(key);
  };
  for (const { elementId, language, proposals: words } of proposals) {
    for (const word of words) {
      const row = add(elementId, language, word.normalize('NFC'));
      if (!row.channels.includes('stage4.5_proposal')) row.channels.push('stage4.5_proposal');
    }
  }

  for(const proposal of documentaryProposals){
    if(!proposal.elementId||!proposal.language||!proposal.lemma||!proposal.source||!proposal.locator||proposal.status!=='proposal_only')throw Error('Invalid documentary discovery proposal');
    const row=add(proposal.elementId,proposal.language,proposal.lemma.normalize('NFC'));
    if(!row.channels.includes('documentary_branch_proposal'))row.channels.push('documentary_branch_proposal');
    (row.documentaryProposals??=[]).push(proposal);
  }

  const graphNodes = new Map(classifier.graph.snapshot().nodes.map(row => [row.id, row]));
  const outgoing = new Map();
  for (const edge of classifier.graph.relations()) {
    if (!edge.pathEligible) continue;
    const steps = outgoing.get(edge.from) ?? [];
    steps.push(edge.to);
    outgoing.set(edge.from, steps);
  }
  const done = new Set();
  for (const binding of bindings) {
    for (const { anchor } of binding.routes) {
      const branch = stable([binding.familyId, binding.language, anchor]);
      if (done.has(branch)) continue;
      done.add(branch);
      const pending = [anchor], seen = new Set();
      while (pending.length) {
        const node = pending.pop();
        if (seen.has(node)) continue;
        seen.add(node);
        pending.push(...(outgoing.get(node) ?? []));
        const target = graphNodes.get(node);
        if (node === anchor || target.kind !== 'lexeme' || target.language !== binding.language) continue;
        const row = add(binding.elementId, binding.language, target.form);
        if (!row.channels.includes('reviewed_graph')) row.channels.push('reviewed_graph');
        const answer = classifier.classify({ ...binding, lemma: target.form, routes: [{ anchor, target: node }] });
        row.routes.push({ anchor, target: node, classification: answer.status, modelId: answer.modelId,
          evidence: answer.evidence });
      }
    }
  }

  const rows = [...dedup].sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([, row]) => row);
  const receipts = [];
  for (const source of sourceLock.sources) {
    const local = rows.filter(row => row.language === source.language);
    const loaded = await sourceLoader(source, local.map(row => row.lemma), directory);
    receipts.push(loaded.receipt);
    const exact = new Map();
    for (const hit of loaded.rows) {
      const spelling = hit.spelling.normalize('NFC');
      const matches = exact.get(spelling) ?? [];
      matches.push({ sourceId: source.id, sha256: source.sha256, rank: hit.rank, ipm: hit.ipm });
      exact.set(spelling, matches);
    }
    for (const row of local) row.observations.push(...(exact.get(row.lemma) ?? []));
  }
  // 4.5 used this threshold to diagnose coverage of common forms. It never
  // governs model classification, membership, filtering or stopping.
  const common = rows.filter(row => row.observations.some(observation => observation.ipm >= 100));
  const graph = rows.filter(row => row.channels.includes('reviewed_graph'));
  return { rows, receipts, summary: { rows: rows.length, graph: graph.length,
    graphModelCandidates: graph.filter(row => row.routes.some(route => route.modelId)).length,
    proposals: rows.filter(row => row.channels.includes('stage4.5_proposal')).length,
    withPositiveSpelling: rows.filter(row => row.observations.some(observation => observation.ipm > 0)).length,
    common: common.length, commonWithGraph: common.filter(row => row.routes.some(route => route.modelId)).length,
    stopped: false, exhaustive: false } };
}
