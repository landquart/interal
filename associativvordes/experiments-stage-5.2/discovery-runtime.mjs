// Experimental derivative of integration-stage-4.9/discovery.mjs at frozen base 22a6e8ca; only source retrieval is changed.
import { indexedMemorySource } from './search.mjs';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { discoverFamily, makeMemorySource } from '../discovery-stage-4.5/engine.mjs';
import { lexicalKey } from '../integration-stage-4.9/policy.mjs';

export function discoverOptimizedFamilies({ plans, rows, classifier, bindings, modelSearch, proposals }) {
  const documentary = new Map(), exactDecisions = new Map(), byScope = new Map();
  for (const row of rows) {
    const { elementId, language, lemma, lexemeId, senseId } = row.scope;
    const identity = row.identity;
    if (identity?.exists && identity.senseVerified) {
      const id = 'reading:' + digest(row.scope);
      documentary.set(id, { id, source: '4.6 verified dictionary reading', revision: '4.6 development snapshot',
        locator: identity.sourceLocator ?? identity.sources.map(source => source.id), kind: 'dictionary',
        language, lemma, lexemeId, senseIds: [senseId] });
    }
    const key = lexicalKey(elementId, language, lemma);
    const matches = exactDecisions.get(key) ?? [];
    matches.push(row);
    exactDecisions.set(key, matches);
    byScope.set(digest(row.scope), row);
  }
  for (const row of modelSearch.rows) {
    for (const obs of row.observations) {
      const id = 'corpus:' + digest([row.language, obs.sourceId, obs.rank]);
      documentary.set(id, { id, source: obs.sourceId, revision: obs.sha256, locator: obs.rank, kind: 'frequency',
        language: row.language, lemma: row.lemma, formOnly: true, ipm: obs.ipm, frequencyScope: 'source_lemma_unallocated' });
    }
  }
  const nodes = new Map(classifier.graph.snapshot().nodes.map(node => [node.id, node]));
  const outgoing = new Map();
  for (const edge of classifier.graph.relations()) {
    if (!edge.pathEligible) continue;
    const edges = outgoing.get(edge.from) ?? [];
    edges.push(edge);
    outgoing.set(edge.from, edges);
  }
  const graph = { fingerprint: classifier.graph.fingerprint, node: id => nodes.get(id),
    outgoing: id => outgoing.get(id) ?? [] };
  const records = [...documentary.values()];
  const source = indexedMemorySource(makeMemorySource(records), records);
  const results = [];
  for (const plan of plans) {
    if (plan.policy.state === 'blocked_by_lexical_type') continue;
    const local = rows.filter(row => row.scope.elementId === plan.elementId);
    const known = local.filter(row => row.correspondence?.status === 'confirmed' &&
      /^\p{L}[\p{L}\p{M}]*$/u.test(row.scope.nationalForm) && row.correspondence.decisions?.some(decision =>
        decision.status === 'confirmed' && decision.checks?.localizable &&
        (decision.surface ?? decision.nationalForm) === row.scope.nationalForm));
    const graphSeeds = bindings.filter(row => row.elementId === plan.elementId).flatMap(row => row.routes.map(route =>
      ({ nodeId: route.anchor, origin: { channel: 'documented_graph', review: row.reference } })));
    const modelCache = proposals.filter(row => row.elementId === plan.elementId);
    const nativeCandidates=modelSearch.rows.filter(row=>row.elementId===plan.elementId).flatMap(row=>(row.documentaryProposals??[]).map(proposal=>({language:row.language,lemma:row.lemma,origin:{channel:'documentary_branch_proposal',source:proposal.source,locator:proposal.locator,base:proposal.base,establishesMembership:false}})));
    const discovered = discoverFamily({
      plan: { elementId: plan.elementId, familyId: plan.familyId, form: plan.form, meaning: plan.meaning, graphSeeds, ...(nativeCandidates.length?{nativeCandidates}:{}) },
      source, graph, modelCache, reviewedSeeds: known.map(row => ({ query: row.scope, form: row.scope.nationalForm })),
      reviewEvaluator: query => byScope.get(digest(query))?.correspondence
    });
    const candidates = discovered.candidates.map(candidate => {
      const decisions = exactDecisions.get(lexicalKey(plan.elementId, candidate.language, candidate.lemma)) ?? [];
      return { ...candidate, scopes: decisions.filter(row => candidate.observations.some(observation =>
        observation.lexemeId === row.scope.lexemeId && observation.senseIds?.includes(row.scope.senseId))).map(row => row.scope),
      unallocated: !candidate.observations.length || candidate.observations.some(row => row.formOnly) };
    });
    results.push({ ...discovered, candidates });
  }
  return { searchStats: source.stats, discovery: { schema: 'interal-stage49-discovery/1', sourceFingerprint: source.fingerprint, families: results,
    inventory: { records: documentary.size, sourceScope: 'documented development readings and exact observations for 4.5 proposals/graph targets',
      openVocabularyExhausted: false, matchedFrequencySources: modelSearch.receipts.filter(row => row.availability === 'verified').length } } };
}
