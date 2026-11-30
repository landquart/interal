import { scopeKey, STATUS } from '../semantic-stage-4.6/engine.mjs';
import { scoreSources } from '../frequency-stage-4.7/scoring.mjs';
import { buildModelRegistry } from './registry.mjs';

export const sources = [{ id: 'fixture-norm', language: 'en', category: 'normative' },
  { id: 'fixture-web', language: 'en', category: 'web' }];
export function fixture(lemma, component, ipm, strength, kind = 'root') {
  const scope = { familyId: 'fixture:' + kind, elementId: 'fixture:element:' + kind, language: 'en',
    lemma, lexemeId: 'lexeme:' + lemma, senseId: 'sense:' + lemma, nationalForm: 'fixture' };
  const observations = ipm.map((value, i) => ({ sourceId: sources[i].id, ipm: Array.isArray(value) ? value : [value, value] }));
  return { scope, workingMembership: true, lexicalHead: 'head:' + lemma, elementKind: kind,
    linguisticStatus: STATUS.admissible, association: { A: [strength, strength] },
    frequency: { status: 'confirmed', scope: scopeKey(scope), observations, ...scoreSources(sources, observations) },
    component };
}
export function runSelection(decisions, previous = undefined) {
  const bindings = decisions.flatMap(row => row.component ? [{
    ...row.scope, scope: scopeKey(row.scope), element: 'fixture', kind: row.elementKind, component: row.component
  }] : []);
  const classifier = {
    fingerprint: 'fixture',
    classify(binding) {
      return { status: 'confirmed', modelId: 'fixture:' + binding.kind + ':' + binding.component,
        component: { id: binding.component }, alternatives: [], candidates: [binding.component], evidence: ['fixture'] };
    }
  };
  return buildModelRegistry({ decisions, classifier, bindings, sources, previous });
}
export function selectionControls() {
  const root = [
    fixture('first', 'same', [200, 1], 100),
    fixture('higher-F', 'same', [40, 35], 70),
    ...[1, 2, 3, 4, 5, 6].map(i => fixture('distinct-' + i, 'distinct-' + i, [30 + i * 2, 45], 30 + i * 10))
  ];
  const affix = [1, 2, 3, 4, 5, 6].map(i => fixture('affix-' + i, 'branch-' + i, [i / 10, i / 2], 100 - i * 10, 'affix'));
  return [{ kind: 'root_or_preposition', rows: root, registry: runSelection(root) },
    { kind: 'affix', rows: affix, registry: runSelection(affix) }];
}

export function oracleTrace() {
  const comparisons = selectionControls();
  const catalog = comparisons.flatMap(row => row.registry.preservedWorking);
  const selected = comparisons.flatMap(({ registry }) => registry.samples.flatMap(sample =>
    sample.selection.map(item => ({ membership_id: item.scope, model_id: item.modelId, language: sample.language }))));
  return { languages: ['de', 'en', 'es', 'fr', 'it', 'ru'], family_cap: null, catalog,
    protected_membership_ids: comparisons.flatMap(row => row.rows.map(x => scopeKey(x.scope))),
    calculation_sample: selected,
    representative_controls: comparisons.flatMap(({ registry, rows }) => registry.models.map(model => ({
      complete: true, chosen: model.representative,
      members: rows.filter(row => model.working.includes(scopeKey(row.scope))).map(row =>
        ({ id: scopeKey(row.scope), F: row.frequency.interval, membership: 'confirmed' }))
    }))),
    top_model_controls: comparisons.map(({ kind, registry, rows }) => ({
      route: kind, chosen: registry.samples[0].selection.map(item => item.modelId),
      candidates: registry.models.map(model => {
        const row = rows.find(row => scopeKey(row.scope) === model.representative);
        return { model_id: model.id, F: row.frequency.nominal, A: row.association.A[0],
          membership: 'confirmed', alphabetical_key: row.scope.lemma };
      })
    }))
  };
}
