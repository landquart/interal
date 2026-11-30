"""Check traces against the stage 3.3 oracle; missing traces stay unassessed."""
from collections import Counter

import reference as ref

CONTROL_LANGUAGES = {'de', 'en', 'es', 'fr', 'it', 'ru'}


def check_trace(trace):
    checks = []

    def check(name, passed, *, needs_review=False):
        status = 'unassessed' if passed is None else 'pass' if passed else 'failed'
        checks.append({'check': name, 'status': status,
                       'kind': 'linguistic_review_required' if needs_review else 'formal_contract'})

    languages = trace.get('languages')
    check('control_languages', set(languages) == CONTROL_LANGUAGES if languages is not None else None)
    complete = trace.get('catalog')
    selected = trace.get('calculation_sample')
    preserved = trace.get('protected_membership_ids')
    if complete is None:
        check('catalog_sample_separation', None)
        check('confirmed_retention', None)
    else:
        catalog_ids = set(complete)
        check('catalog_sample_separation', {r['membership_id'] for r in selected} <= catalog_ids if selected is not None else None)
        check('confirmed_retention', set(preserved) <= catalog_ids if preserved is not None else None)
    check('no_arbitrary_family_cap', trace['family_cap'] is None if 'family_cap' in trace else None)
    check('national_correspondence_admissibility', None, needs_review=True)
    if selected is not None:
        choices = Counter((r['language'], r['model_id']) for r in selected)
        check('unique_models', all(count == 1 for count in choices.values()))
    else:
        check('unique_models', None)
    for match in trace.get('approximate_matches', []):
        left, right = match['query'], match['candidate']
        limit = ref.approx_limit(len(left))
        check('approximate_search', limit is not None and 0 < ref.levenshtein(left, right) <= limit)
    for freq in trace.get('frequency_controls', []):
        categories = freq['source_categories']
        if freq.get('kind') == 'affix':
            oracle = ref.affix_frequency(categories, freq['selected_source_observations'])
        else:
            oracle = ref.frequency(categories, freq['observations'])
        def numeric_tree(value):
            if isinstance(value, dict):
                return {key: numeric_tree(item) for key, item in value.items()}
            if isinstance(value, (list, tuple)):
                return [numeric_tree(item) for item in value]
            return None if value is None else float(value)
        check('frequency_oracle', numeric_tree(oracle) == numeric_tree(freq['reported']))
    for stop in trace.get('stop_proofs', []):
        check('search_stopping', not stop['claimed'] or ref.can_stop(**stop['evidence']))
    for test in trace.get('representative_controls', []):
        oracle = ref.possible_representatives(test['members'], complete=test['complete'])
        check('representative_choice', test['chosen'] in oracle['possible'] if test['complete'] else None)
    for test in trace.get('top_model_controls', []):
        oracle = ref.top_models_point(test['candidates'], route=test['route'])
        check('ranking', ref.valid_top_set(test['chosen'], oracle))
    check('element_acceptance', None, needs_review=True)
    return checks
