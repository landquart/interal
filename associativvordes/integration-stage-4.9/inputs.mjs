import { readFile } from 'node:fs/promises';
import { run as evaluateDevelopment, compileDevelopment } from '../semantic-stage-4.6/development.mjs';
import { replayNative } from '../semantic-stage-4.6/native.mjs';
import { STATUS, scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { createRootClassifier } from '../root-selection-stage-4.1/classifier.mjs';
import { compileModelClassifier } from '../model-stage-4.8/classifier.mjs';
import { components, documentaryGraph } from '../model-stage-4.8/documentary.mjs';
import { digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { routeElement } from './policy.mjs';

export const readJson = async path => JSON.parse(await readFile(path, 'utf8'));
export const local = path => new URL(path, import.meta.url);

export function bindReviewedHeads(rows, bindings, reviews, graph) {
  const nodes = new Map(graph.snapshot().nodes.map(row => [row.id, row]));
  const references = new Map(bindings.map(row => [row.reference, row]));
  const byScope = new Map(rows.map(row => [scopeKey(row.scope), row]));
  const assignments = new Map();
  for (const [reference, target, headNode, headMeaning, rationale] of reviews) {
    const binding = references.get(reference);
    const row = binding && byScope.get(binding.scope);
    const word = nodes.get(target), head = nodes.get(headNode);
    if (!row || row.linguisticStatus !== STATUS.admissible ||
        row.identity?.senseRecord && row.identity.senseRecord.lexemeId !== row.scope.lexemeId ||
        row.identity?.lexemeId !== row.scope.lexemeId || row.identity?.senseId !== row.scope.senseId ||
        !binding.routes.some(route => route.target === target) || word?.form !== row.scope.lemma ||
        !headMeaning || !rationale || head?.language !== row.scope.language || !['lexeme', 'head'].includes(head.kind) ||
        assignments.has(binding.scope) || row.lexicalHead) throw Error('Invalid or already assigned head review: ' + reference);
    const graphPath = graph.paths({ from: headNode, to: target });
    if (!graphPath.exhaustive || !graphPath.paths.length || !graphPath.paths.every(path => path.derivations.length)) {
      throw Error('Head requires a complete directed derivation: ' + reference);
    }
    const ids = [...new Set(graphPath.paths.flatMap(path => path.evidence))].sort();
    const evidence = graph.evidence(ids);
    if (!evidence.length || evidence.some(source => source?.authority !== 'documentary')) throw Error('Head evidence not documentary');
    const headId = 'head:interal-reviewed:' + digest([head.language, head.id, headMeaning]);
    assignments.set(binding.scope, {
      status: 'confirmed', identity_kind: 'historically_reviewed_lexical_head', version: 1,
      source: '4.9 exact documentary head review', headId, form: head.form, headMeaning,
      lexemeId: row.scope.lexemeId, senseId: row.scope.senseId, familyId: row.scope.familyId,
      relation: 'derivation', headNode, target, paths: graphPath.paths, evidence, reference, rationale
    });
  }
  return rows.map(row => {
    const head = assignments.get(scopeKey(row.scope));
    if (!head) return row;
    const heads = [...(row.identity.heads ?? []), head];
    if (heads.filter(item => item.status === 'confirmed').length !== 1) throw Error('Conflicting head decisions');
    return { ...row, lexicalHead: head.headId, headAlternatives: heads, identity: { ...row.identity, heads } };
  });
}

export async function collectInputs(options) {
  const [catalogue, historical, bindingRows, reviews] = await Promise.all([
    '../root-selection-stage-4.1/catalogue.json', '../historical-analysis-stage-4.3/reviewed-graph.json',
    '../model-stage-4.8/bindings.json', './head-reviews.json'
  ].map(path => readJson(local(path))));
  const rootClassifier = createRootClassifier(catalogue);
  const review = evaluateDevelopment(options);
  const native = replayNative(options);
  const prior = [...review.decisions, ...native.decisions.map(row => row.decision)];
  const byReference = new Map();
  for (const row of prior) {
    for (const source of row.sourceRows ?? []) byReference.set(source.id, row);
    if (row.identity?.sourceLocator?.id) byReference.set(row.identity.sourceLocator.id, row);
  }
  const bindings = bindingRows.map(([reference, language, element, lemma, nationalForm, anchor, target]) => {
    const row = byReference.get(reference);
    if (!row || row.scope.language !== language || row.scope.lemma !== lemma ||
        row.scope.nationalForm !== nationalForm || row.linguisticStatus !== STATUS.admissible) throw Error('Stale binding: ' + reference);
    return { scope: scopeKey(row.scope), reference, element, elementId: row.scope.elementId,
      familyId: row.scope.familyId, kind: 'root', language, lemma, nationalForm, routes: [{ anchor, target }] };
  });
  const supplement = documentaryGraph(historical);
  const classifier = compileModelClassifier({ historical, supplement, marks: supplement.marks, components });
  const plans = [...compileDevelopment().plan.values()].map(plan => ({ ...plan,
    policy: routeElement(plan, rootClassifier({ kind: plan.kind === 'root' ? 'normative_root' : plan.kind,
      form: plan.form, ...(plan.kind === 'root' ? { rootId: plan.elementId } : {}) })) }));
  const byElement = new Map(plans.map(plan => [plan.elementId, plan]));
  const enriched = bindReviewedHeads(prior, bindings, reviews, classifier.graph);
  const linguistic = enriched.map(row => {
    const plan = byElement.get(row.scope.elementId);
    if (!plan) throw Error('Decision outside planned normative scope');
    const scoped = { ...row, elementKind: plan.kind };
    if (plan.policy.state !== 'blocked_by_lexical_type') return scoped;
    return { ...scoped, workingMembership: false, establishesMembership: false, status: STATUS.unknown, linguisticStatus: null,
      reasons: [...row.reasons, 'element_lexical_type_requires_distinct_route'] };
  });
  return { review, prior, linguistic, plans, bindings, classifier };
}
