import { stable } from '../lexical-identity-stage-4.2/identity.mjs';

export const LANGUAGES = Object.freeze(['en', 'de', 'fr', 'es', 'it', 'ru']);
export const STEPS = Object.freeze(['target_meaning', 'standalone_word', 'internationalism', 'common_indoeuropean',
  'potential_associativity', 'normative_root', 'national_correspondence', 'six_language_discovery',
  'historical_morphology', 'scoped_semantics', 'deformation_gate', 'frequency', 'coverage',
  'derivational_models', 'representative_F', 'calculation_sample', 'scores']);

const rootTypes = new Set(['internationalism', 'common_indo_european']);
export function routeElement(plan, rootDecision) {
  if (!plan?.form || !plan.meaning || !plan.elementId) throw Error('Incomplete element scope');
  if (plan.kind === 'root') {
    const screen = rootDecision?.normativeForm && rootDecision.normativeForm !== plan.form ? null : rootDecision;
    return { kind: 'root', form: plan.form, targetMeaning: plan.meaning, rootDecision: screen ?? null,
      state: rootTypes.has(screen?.lexicalType) ? 'blocked_by_lexical_type' :
        screen?.lexicalType === 'potential_associative' ? 'potential_associative' : 'retained_catalogue_type_pending',
      steps: STEPS.map(id => ({ id, applicability: 'applies' })) };
  }
  if (!['preposition', 'affix'].includes(plan.kind)) throw Error('Unknown normative element kind: ' + plan.kind);
  return { kind: plan.kind, form: plan.form, targetMeaning: plan.meaning, rootDecision: null,
    state: 'grammatical_function_review',
    steps: STEPS.map((id, i) => ({ id, applicability: i < 1 || i >= 6 ? 'applies' : 'root_only' })) };
}

// This is a calculation-only proof. The full index always keeps its frontier.
export function calculationStop({ completeInventory, retainedP, remainingUpperP }) {
  const bound = value => Number.isFinite(value) && value >= 0 && value <= 100;
  return completeInventory === true && retainedP.length === 5 && remainingUpperP.length > 0 &&
    retainedP.every(bound) && remainingUpperP.every(bound) && Math.max(...remainingUpperP) < Math.min(...retainedP);
}

export const lexicalKey = (element, language, lemma) => stable([element, language, lemma.normalize('NFC')]);
