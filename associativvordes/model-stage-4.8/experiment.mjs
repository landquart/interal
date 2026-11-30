import { lexicalModelDescriptor } from '../js/candidate-model-family.js';
import { stable } from '../lexical-identity-stage-4.2/identity.mjs';

const ratio = (value, total) => total ? value / total : null;
const counts = items => Object.fromEntries([...new Set(items)].sort().map(key => [key, items.filter(x => x === key).length]));

function legacy(row) {
  const descriptor = lexicalModelDescriptor({ word: row.word }, row.element, row.language, row.kind);
  return descriptor.key || null;
}

function terminalDictionary(answer) {
  const terminal = answer.alternatives.map(route => route.chain.at(-1)?.component ?? null);
  const known = new Set(terminal);
  return known.size === 1 ? terminal[0] : null;
}

export function evaluateControls(controls, classifier) {
  // The graph receives only route endpoints and the exact input scope.
  const cases = controls.map(([language, element, kind, word, pos, anchor, target, reference, inflection], index) => {
    const request = { familyId: 'development:' + element, language, kind, element, routes: [{ anchor, target }],
      ...(inflection ? { inflection, surface: word } : { lemma: word }) };
    const hybrid = classifier.classify(request);
    const graph = classifier.classify(request, 'graph');
    const strip = word.toLocaleLowerCase(language);
    const tail = Array.from(strip).slice(-3).join('');
    return { id: index + 1, language, element, kind, word, reference, status: hybrid.status,
      candidates: hybrid.candidates, models: {
        final_three_graphemes: tail, part_of_speech: pos,
        previous_parser: legacy({ language, element, kind, word }), terminal_dictionary: terminalDictionary(hybrid),
        reviewed_graph: graph.component?.id ?? null, hybrid: hybrid.component?.id ?? null
      } };
  });
  const methods = Object.keys(cases[0].models);
  const score = data => Object.fromEntries(methods.map(method => {
    const reference = new Set(), recovered = new Set();
    let same = 0, different = 0, falseMerge = 0, falseSplit = 0, absent = 0;
    for (const [i, row] of data.entries()) {
      if (!row.reference) continue;
      const scope = stable([row.language, row.element, row.kind]);
      reference.add(stable([scope, row.reference]));
      if (row.models[method]) recovered.add(stable([scope, row.reference]));
      for (const other of data.slice(i + 1)) {
        if (!other.reference || stable([other.language, other.element, other.kind]) !== scope) continue;
        const expected = row.reference === other.reference;
        if (expected) same++; else different++;
        if (!row.models[method] || !other.models[method]) { absent++; continue; }
        const actual = row.models[method] === other.models[method];
        if (expected && !actual) falseSplit++;
        if (!expected && actual) falseMerge++;
      }
    }
    const emitted = data.filter(row => row.models[method]);
    const wrongUnsupported = emitted.filter(row => !row.reference).length;
    const positive = data.filter(row => row.reference);
    const falseNegative = positive.length - emitted.length + wrongUnsupported;
    const joint = same + different - absent;
    const completeClusters = [...reference].filter(id => {
      const [scope, label] = JSON.parse(id);
      const local = positive.filter(row => stable([row.language, row.element, row.kind]) === scope);
      const members = local.filter(row => row.reference === label);
      const key = members[0].models[method];
      return !!key && members.every(row => row.models[method] === key) &&
        local.every(row => row.reference === label || row.models[method] !== key);
    }).length;
    return [method, {
      emitted: emitted.length, unresolved: data.length - emitted.length, referenceModels: reference.size,
      modelsWithAnyAssignment: recovered.size, modelCoverage: ratio(recovered.size, reference.size),
      completeClusters, completeClusterCoverage: ratio(completeClusters, reference.size),
      samePairs: same, differentPairs: different, unassessedPairs: absent,
      falseMerge, falseSplit, incorrectUnsupportedAssignments: wrongUnsupported, unassignedPositive: falseNegative,
      pairAccuracy: ratio(joint - falseMerge - falseSplit, joint),
      exactComponentMatches: ['hybrid', 'reviewed_graph'].includes(method) ?
        positive.filter(row => row.models[method] === row.reference).length : null
    }];
  }));
  return { scope: 'open documentary development controls', cases, counts: counts(cases.map(row => row.status)),
    overall: score(cases), byLanguage: Object.fromEntries([...new Set(cases.map(row => row.language))]
      .sort().map(language => [language, score(cases.filter(row => row.language === language))])) };
}
