import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { scopeKey } from '../semantic-stage-4.6/engine.mjs';
import { compileModelClassifier } from './classifier.mjs';
import { components, documentaryGraph } from './documentary.mjs';
import { evaluateControls } from './experiment.mjs';
import { fixture, runSelection, selectionControls } from './selection-controls.mjs';

const readJson = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const historical = readJson('../historical-analysis-stage-4.3/reviewed-graph.json');
const supplement = documentaryGraph(historical);
const classifier = compileModelClassifier({ historical, supplement, marks: supplement.marks, components });

test('documentary controls reproduce expected models in all six languages', () => {
  const results = evaluateControls(readJson('./controls.json'), classifier);
  assert.equal(Object.keys(results.byLanguage).length, 6);
  for (const row of results.cases) assert.equal(row.models.hybrid, row.reference, row.word);
  assert.ok(results.overall.previous_parser.falseSplit > 0);
  assert.ok(results.overall.previous_parser.incorrectUnsupportedAssignments > 0);
  assert.ok(results.overall.part_of_speech.falseMerge > 0);
  assert.equal(results.cases.find(row => row.word === 'unkindness').status, 'ambiguous');
  for (const word of ['regulations', 'Regulierungen']) assert.equal(results.cases.find(row => row.word === word).status, 'confirmed');
});

test('one model survives an attested spelling change and later derivation', () => {
  const view = structuredClone(supplement);
  const panner = { id: 'test-fr-pain-to-panner', from: 'fr-pain', to: 'fr-panner', type: 'derivation',
    direction: 'base_to_result', status: 'proven', formation: 'suffixal', evidence: ['fr-paner'],
    review: { reviewer: 'fixture', rationale: 'Exercise the documented historical spelling.' } };
  view.edges.push(panner);
  view.marks.push({ edge: panner.id, element: 'pan', language: 'fr', component: 'fr-pan-verb',
    evidence: ['fr-paner'], rationale: 'One historical culinary formation through both spellings.' });
  const withSpelling = compileModelClassifier({ historical, supplement: view, marks: view.marks, components });
  const request = target => ({ familyId: 'pan', language: 'fr', kind: 'root', element: 'pan',
    routes: [{ anchor: 'fr-pain', target }] });
  const old = classifier.classify(request('fr-panure'));
  const current = withSpelling.classify(request('fr-panure'));
  assert.equal(current.modelId, old.modelId);
  assert.equal(current.alternatives.length, 2);
  assert.ok(current.alternatives.some(row => row.chain.some(step => step.relation === 'orthographic_correspondence')));
});

test('graph auto-binding requires exact lexeme and sense plus an attested anchor', () => {
  const base = structuredClone(supplement);
  const target = base.nodes.find(x => x.id === 'm48:en-animation');
  target.lexemeId = 'l';
  target.senseIds = ['s'];
  base.nodes.push({ id: 'test-element', language: 'interal', form: 'anim', branch: 'enliven', kind: 'element', elementKind: 'root' });
  base.edges.push({ id: 'test-anchor', from: 'test-element', to: 'm48:la-animare', type: 'normative_anchor',
    status: 'proven', direction: 'base_to_result', evidence: ['m48:animation'],
    review: { reviewer: 'fixture', rationale: 'test supplied scope binding' } });
  const compiled = compileModelClassifier({ historical, supplement: base, marks: base.marks, components });
  const scope = { familyId: 'anim', elementId: 'test-element', language: 'en', lemma: 'animation',
    lexemeId: 'l', senseId: 's', nationalForm: 'anim' };
  assert.equal(compiled.classify(compiled.bindExactScope({ scope })).component.id, 'en-anim-ation');
  assert.equal(compiled.bindExactScope({ scope: { ...scope, senseId: 'other' } }), null);
  assert.equal(compiled.bindExactScope({ scope: { ...scope, lexemeId: 'homonym' } }), null);
});

test('select F before P and cap only the calculation sample', () => {
  const [{ registry, rows }, { registry: affixes }] = selectionControls();
  const same = registry.models.find(row => row.component.id === 'same');
  assert.equal(same.representative, scopeKey(rows[1].scope));
  assert.ok(rows[0].frequency.observations[0].ipm[0] > rows[1].frequency.observations[0].ipm[0]);
  assert.ok(rows[0].frequency.nominal > rows[1].frequency.nominal * 0.7);
  assert.equal(registry.samples[0].selection.length, 5);
  assert.equal(registry.models.length, 7);
  assert.equal(registry.preservedWorking.length, 8);
  assert.equal(new Set(registry.samples[0].selection.map(row => row.modelId)).size, 5);
  assert.equal(affixes.samples[0].policy, 'F');
  assert.equal(affixes.samples[0].selection.length, 5);
  assert.equal(affixes.models.length, 6);
  assert.equal(affixes.samples[0].support.models, 5);
  assert.ok(affixes.samples[0].support.observations[0].ipm[0] > 1);
});

test('overlap, exact ties and unassigned competitors leave no final representative', () => {
  for (const values of [[[5, 7], [5, 7]], [6, 6]]) {
    const rows = [fixture('alpha', 'same', [6, 6], 100), fixture('beta', 'same', values, 20)];
    const { models, samples, preservedWorking } = runSelection(rows);
    assert.equal(models[0].representative, null);
    assert.equal(models[0].possibleRepresentatives.length, 2);
    assert.equal(samples[0].status, 'undetermined');
    assert.equal(samples[0].selection.length, 0);
    assert.equal(preservedWorking.length, 2);
  }
  const unresolved = runSelection([fixture('small', 'same', [1, 2], 20), fixture('unclassified', null, [100, 100], 100)]);
  assert.equal(unresolved.models[0].representative, null);
  assert.equal(unresolved.models[0].pending.length, 1);
  assert.equal(unresolved.samples[0].pending.length, 1);
  assert.equal(unresolved.preservedWorking.length, 2);
});

test('a later higher-F member replaces the representative without removing members or changing the model ID', () => {
  const before = [fixture('earlier', 'same', [5, 8], 100)];
  const first = runSelection(before);
  const after = [...before, fixture('later', 'same', [15, 20], 40)];
  const second = runSelection(after, first);
  assert.equal(second.models[0].id, first.models[0].id);
  assert.equal(second.models[0].representative, scopeKey(after[1].scope));
  assert.equal(second.preservedWorking.length, 2);
  assert.equal(second.history.at(-1).changes.length, 1);
  const repeated = runSelection(after, second);
  assert.equal(repeated.fingerprint, second.fingerprint);
  assert.deepEqual(repeated.history, second.history);
});

test('a rejected or frequency-unconfirmed reading cannot become a working member', () => {
  const entry = fixture('reading', 'same', [6, 6], 50);
  const pending = { ...entry, workingMembership: false, frequency: { ...entry.frequency, status: 'unknown' } };
  const registry = runSelection([pending]);
  assert.equal(registry.preservedWorking.length, 0);
  assert.equal(registry.models.length, 1);
  assert.equal(registry.samples[0].selection.length, 0);
  assert.throws(() => runSelection([{ ...pending, workingMembership: true }]));
});

test('two readings of one lexeme contribute at most one calculation representative', () => {
  const entry = fixture('shared-word', 'same', [20, 25], 60);
  const scope = { ...entry.scope, senseId: 'another-reading-of-the-same-lexeme' };
  const equivalent = { ...entry, scope };
  const registry = runSelection([entry, equivalent]);
  assert.equal(registry.models[0].representativeLexeme, entry.scope.lexemeId);
  assert.equal(registry.preservedWorking.length, 2);
  assert.equal(registry.samples[0].selection.length, 1);
  const divergent = runSelection([entry, { ...equivalent, association: { A: [50, 80] } }]);
  assert.equal(divergent.models[0].representativeLexeme, entry.scope.lexemeId);
  assert.equal(divergent.models[0].representative, null);
  assert.equal(divergent.samples[0].status, 'undetermined');
});
