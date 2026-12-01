import { compileGraph, digest } from '../historical-analysis-stage-4.3/graph.mjs';
import { stable } from '../lexical-identity-stage-4.2/identity.mjs';

const formation = new Set(['derivation', 'composition']);
const transparent = new Set(['borrowing', 'inheritance', 'morphological_alternation', 'phonetic_change',
  'orthographic_correspondence', 'present_stem', 'supine_stem', 'other_derived_stem']);
const kinds = new Set(['root', 'preposition', 'affix']);
const roles = new Set(['prefix', 'suffix', 'component', 'verbalization']);
const order = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const unique = values => [...new Set(values)].sort(order);

export function compileModelClassifier({ historical, supplement, components, marks, pathResolver }) {
  const graph = compileGraph({
    nodes: [...historical.nodes, ...(supplement.nodes ?? [])],
    edges: [...historical.edges, ...(supplement.edges ?? [])],
    evidence: [...historical.evidence, ...(supplement.evidence ?? [])],
    analyses: [...(historical.analyses ?? []), ...(supplement.analyses ?? [])]
  });
  const findPaths=pathResolver?pathResolver(graph):q=>graph.paths(q);
  const nodes = new Map(graph.snapshot().nodes.map(row => [row.id, row]));
  const relations = new Map(graph.relations().map(row => [row.id, row]));
  const firstComponents = new Map();
  for (const component of components) {
    if (!component.id || firstComponents.has(component.id) || !component.language ||
      !roles.has(component.role) || !component.form || !component.function) throw Error('Invalid canonical component');
    firstComponents.set(component.id, component);
  }
  const byEdge = new Map();
  for (const mark of marks) {
    const relation = relations.get(mark.edge);
    const component = firstComponents.get(mark.component);
    if (!relation || !formation.has(relation.type) || !mark.element || !mark.rationale ||
      !mark.evidence?.length || graph.evidence(mark.evidence).some(row => row?.authority !== 'documentary') ||
      !mark.evidence.some(id => relation.evidence.includes(id)) ||
      (mark.component === null && !mark.transparent) || (mark.component !== null &&
        (!component || component.language !== mark.language || mark.transparent ||
          (mark.independentPrefix && component.role !== 'prefix')))) throw Error('Invalid edge component annotation');
    const key = stable([mark.edge, mark.element, mark.language]);
    if (byEdge.has(key)) throw Error('Duplicate edge component annotation');
    byEdge.set(key, mark);
  }

  // A scoped, reviewed ancestry link may preserve an already proven first
  // formation without asserting whether transmission was inheritance or loan.
  // Such links cannot establish the first formation or supply an unknown prefix.
  const continuations = new Map();
  for (const mark of supplement.continuations ?? []) {
    const relation=relations.get(mark.edge),key=stable([mark.edge,mark.element,mark.language]);
    if(!relation || relation.type!=='attested_ancestry' || relation.status!=='proven' ||
       !mark.preservesFormation || !mark.noAdditionalIndependentPrefix || !mark.rationale ||
       !mark.evidence?.length || graph.evidence(mark.evidence).some(row=>row?.authority!=='documentary') ||
       !mark.evidence.some(id=>relation.evidence.includes(id)) || continuations.has(key))
      throw Error('Invalid reviewed formation continuation');
    continuations.set(key,mark);
  }

  function inferDocumentedAffix(edge, request) {
    // Surface affixes supplied by the reviewed 4.3 edge are the only
    // automatic alias lookup. A substring in the target supplies no evidence.
    const options = Object.entries(edge.surfaceAffixes ?? {}).filter(([kind])=>['prefixes','suffixes'].includes(kind)).flatMap(([kind, forms]) =>
      forms.flatMap(form => [...firstComponents.values()].filter(component =>
        component.language === request.language && component.role === (kind === 'prefixes' ? 'prefix' : 'suffix') &&
        component.elements?.includes(request.element) && [component.form, ...(component.aliases ?? [])].includes(form))));
    const distinct=new Map(options.map(component=>[component.id,component]));
    if (distinct.size !== 1) return null;
    const [component] = distinct.values();
    return { component: component.id, evidence: edge.evidence,
      independentPrefix: component.role === 'prefix' && edge.formation === 'prefixal' };
  }

  function analyzePath(path, request, approach) {
    let first = null;
    let prefix = null;
    let complete = true;
    const steps = [];
    for (const id of path.steps) {
      const edge = relations.get(id);
      const mark = byEdge.get(stable([id, request.element, request.language])) ??
        (approach === 'hybrid' && formation.has(edge.type) ? inferDocumentedAffix(edge, request) : null);
      const component = firstComponents.get(mark?.component);
      const continuation = first ? continuations.get(stable([id,request.element,request.language])) : null;
      const unresolved = formation.has(edge.type) ? !mark : !transparent.has(edge.type) && !continuation;
      if (unresolved && !first) complete = false;
      if (request.kind === 'root' && unresolved && !prefix &&
        (!edge.formation || edge.formation === 'prefixal') && !transparent.has(edge.type) && !continuation) complete = false;
      if (component && !first) first = component;
      if (component?.role === 'prefix' && mark.independentPrefix && !prefix) prefix = component;
      steps.push({ id, from: edge.from, to: edge.to, relation: edge.type, component: component?.id ?? null,
        evidence: unique([...edge.evidence, ...(mark?.evidence ?? []), ...(continuation?.evidence ?? [])]), unresolved,
        ...(continuation?{reviewedContinuation:true}: {}) });
    }
    const candidate = request.kind === 'root' && prefix ? prefix : first;
    const applicable = request.kind === 'root' || candidate?.role === 'component';
    return { component: applicable ? candidate?.id ?? null : null, complete: complete && !!candidate && applicable,
      chain: steps, evidence: unique(steps.flatMap(row => row.evidence)) };
  }

  function classify(request, approach = 'hybrid') {
    const { familyId, language, kind, element, routes } = request;
    if (!familyId || !kinds.has(kind) || !Array.isArray(routes) || !element || !language) throw Error('Missing model scope');
    const alternatives = [];
    const blockers = [];
    for (const { anchor, target } of routes) {
      const start = nodes.get(anchor), end = nodes.get(target);
      if (!start || !end || end.language !== language || end.kind !== 'lexeme' || request.lemma && end.form.normalize('NFC') !== request.lemma.normalize('NFC')) throw Error('Invalid model route endpoints');
      const terminal = relations.get(request.inflection);
      if (request.inflection && (!terminal || terminal.status !== 'proven' || terminal.type !== 'inflection' ||
        terminal.from !== target || nodes.get(terminal.to).form !== request.surface)) throw Error('Invalid inflection link');
      if (anchor === target) {
        alternatives.push({ anchor, target, component: null, complete: false, chain: [], evidence: [], reason: 'base_without_derivation' });
        continue;
      }
      const paths = findPaths({ from: anchor, to: target });
      for (const path of paths.paths) alternatives.push({ anchor, target, ...analyzePath(path, request, approach) });
      const relevant = new Set([anchor, target, ...alternatives.filter(row => row.anchor === anchor && row.target === target)
        .flatMap(row => row.chain.flatMap(step => [step.from, step.to]))]);
      for (const id of request.competingEdges ?? []) {
        const edge = relations.get(id);
        if (!edge || !relevant.has(edge.from)) throw Error('Invalid competing analysis');
        if (edge.status !== 'proven' || !edge.pathEligible) blockers.push(edge);
      }
      if (!paths.paths.length) alternatives.push({ anchor, target, component: null, complete: false, chain: [],
        evidence: [], reason: 'no_directed_proven_route' });
    }
    const candidates = unique(alternatives.filter(route => route.complete).map(route => route.component));
    const decided = candidates.length === 1 && alternatives.every(route => route.complete) && !blockers.length;
    const component = decided ? firstComponents.get(candidates[0]) : null;
    return {
      status: component ? 'confirmed' : candidates.length > 1 || blockers.length ? 'ambiguous' : 'unresolved',
      modelId: component ? 'model:' + digest([familyId, language, kind, component.id]) : null,
      component, alternatives, candidates, blockers,
      inflection: request.inflection ?? null,
      evidence: unique(alternatives.flatMap(route => route.evidence))
    };
  }
  const exactTargets = new Map();
  const anchors = new Map();
  for (const node of nodes.values()) {
    if (node.kind !== 'lexeme' || !node.lexemeId || !Array.isArray(node.senseIds)) continue;
    for (const sense of node.senseIds) {
      const key = stable([node.language, node.lexemeId, sense]);
      const rows = exactTargets.get(key) ?? [];
      rows.push(node.id);
      exactTargets.set(key, rows);
    }
  }
  for (const edge of relations.values()) {
    if (edge.type !== 'normative_anchor' || edge.status !== 'proven' || edge.direction !== 'base_to_result') continue;
    const rows = anchors.get(edge.from) ?? [];
    rows.push(edge.to);
    anchors.set(edge.from, rows);
  }
  function bindExactScope(decision) {
    const { familyId, elementId, language, lemma, lexemeId, senseId, nationalForm } = decision.scope;
    const element = nodes.get(elementId);
    if (!familyId || element?.kind !== 'element' || !kinds.has(element.elementKind)) return null;
    const end = exactTargets.get(stable([language, lexemeId, senseId])) ?? [];
    const start = anchors.get(elementId) ?? [];
    // Multiple anchor/target combinations retain all documented paths.
    // Disconnected combinations do not assert alternative historical analyses.
    const routes = start.flatMap(anchor => end.filter(target => nodes.get(target).form === lemma &&
      (target === anchor || findPaths({ from: anchor, to: target }).paths.length)).map(target => ({ anchor, target })));
    return routes.length ? { familyId, elementId, element: element.form, kind: element.elementKind,
      language, lemma, nationalForm, routes } : null;
  }

  return { classify, bindExactScope, fingerprint: digest({ graph: graph.fingerprint, components, marks, ...(supplement.continuations?.length?{continuations:supplement.continuations}:{}) }), graph };
}
