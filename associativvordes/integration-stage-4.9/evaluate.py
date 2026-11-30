"""Score the same open stage 3.2 workload with the stage 3.3/3.4 oracle."""
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / part) for part in ('evaluation-stage-3.4', 'evaluation-stage-3.3')]
from methodology import check_trace
import reference as oracle

LABELS = {'confirmed', 'rejected'}


def score(rows, name):
    return oracle.membership([
        {'id': row['id'], 'label': row['reference'] if row['reference'] in LABELS else 'insufficient_evidence',
         'prediction': name(row)}
        for row in rows
    ])


def by(rows, key):
    values = sorted({value for row in rows for value in key(row)}, key=str)
    return {str(value): measure([row for row in rows if value in key(row)]) for value in values}


def measure(rows):
    counts = Counter(row['reference'] for row in rows)
    positive = [row for row in rows if row['reference'] == 'confirmed']
    old_hits = sum(row['baselineCarrier'] for row in positive)
    new_hits = sum(row['carrier'] for row in positive)
    morphology = [row for row in positive if row['morphology'] is not None]
    return {
        'caseCount': len(rows), 'linguisticLabels': dict(counts),
        'baselineCarrierRecall': oracle.div(old_hits, len(positive)),
        'experimentalCarrierRecall': oracle.div(new_hits, len(positive)),
        'baselineCarrierHits': old_hits,
        'experimentalCarrierHits': new_hits,
        'exactScopedReadingsRetrieved': sum(row['exactReadingRecovered'] for row in rows),
        'documentedLinguisticDecision': score(rows, lambda row: row['decision']),
        # These labels are linguistic, so the frequency/head acceptance rate
        # is reported as coverage and does not masquerade as working recall.
        'workingCoverageOfLinguisticPositives': oracle.div(sum(row['working'] for row in positive), len(positive)),
        'originalScopedDecisionsEmitted': sum(row['baselineProof'] != 'not_emitted' for row in rows),
        'recognizedDocumentarySenses': sum(row['linguisticSense'] for row in rows),
        'positiveMorphologyEvidence': sum(row['morphology'] for row in morphology),
        'positiveMorphologyReviewed': len(morphology),
        'positiveAssignedModels': sum(row['model'] is not None for row in positive)
    }


def audit_numbers(index, source_lock):
    rows = sum((index[key] for key in ('working', 'frequencyPending', 'deferred', 'excluded')), [])
    checks = Counter()
    category = {row['id']: row['category'] for row in source_lock['approvedSources']}
    for row in rows:
        f = row['frequency']
        if 'observations' not in f:
            continue
        categories = {record['sourceId']: category[record['sourceId']] for record in f['observations']}
        observations = {obs['sourceId']: {'state': 'ambiguous', 'lo': obs['ipm'][0], 'hi': obs['ipm'][1]}
                        for obs in f['observations']}
        expected = oracle.frequency(categories, observations)
        # Compare using a tolerance for IEEE binary64 log arithmetic.
        modeled = [float(x) for x in expected['F']]
        if any(abs(a-b) > 1e-10 for a,b in zip(modeled, f['interval'])):
            raise AssertionError((row['id'], modeled, f['interval']))
        checks['F'] += 1
        association = row.get('association')
        if association:
            p = oracle.p_bounds(tuple(map(lambda x: Decimal(str(x)), f['interval'])),
                                 tuple(map(lambda x: Decimal(str(x)), association['A'])))
            if any(abs(float(a)-b) > 1e-10 for a,b in zip(p, association['P'])):
                raise AssertionError((row['id'], p, association['P']))
            checks['P'] += 1
            checks['A_point_reviewed'] += bool(association['reviewComplete'])
    return dict(checks)


def main():
    directory = Path(sys.argv[1])
    workload = json.loads((directory / 'evaluation-input.json').read_text())
    index = json.loads((directory / 'experimental-index.json').read_text())['payload']
    lock = json.loads((directory / 'source-lock.json').read_text())
    rows = workload['rows']
    overall = measure(rows)
    methods = ('exact_form', 'formal', 'definition_overlap', 'char_ngram', 'historical',
               'correspondence_only', 'semantic_graph', 'hybrid')
    ablations = {name: score(rows, lambda row: {'positive': 'confirmed', 'negative': 'rejected',
                  'unknown': 'unresolved'}[row['componentPredictions'][name]]) for name in methods}
    correspondence = [row for row in workload['correspondenceControls'] if row['expectedCorrespondence']]
    audited_models = workload['models']['overall']['hybrid']
    trace = {'languages': index['languages'], 'family_cap': None, 'catalog': [row['id'] for row in index['working']],
             'protected_membership_ids': index['modelRegistry']['preservedWorking'],
             'calculation_sample': [{'membership_id': entry['scope'], 'language': sample['language'],
                 'model_id': entry['modelId']} for sample in index['modelRegistry']['samples'] for entry in sample['selection']]}
    trace_checks = check_trace(trace)
    if any(row['status'] == 'failed' for row in trace_checks):
        raise AssertionError(trace_checks)
    regressions = {
        'carrierLossVsProduction': [row['id'] for row in rows if row['reference'] == 'confirmed' and row['baselineCarrier'] and not row['carrier']],
        'remainingMissedPositiveCarriers': [row['id'] for row in rows if row['reference'] == 'confirmed' and not row['carrier']],
        'wrongInclusions': [row['id'] for row in rows if row['reference'] == 'rejected' and row['decision'] == 'confirmed'],
        'unresolvedReference': [row['id'] for row in rows if row['reference'] not in LABELS],
        'nonworkingPositiveReadings': [row['id'] for row in rows if row['reference'] == 'confirmed' and not row['working']]
    }
    output = {'source': workload['production'], 'scope': workload['scope'], 'overall': overall,
              'byLanguage': by(rows, lambda row: [row['language']]),
              'byFamily': by(rows, lambda row: [row['family']]),
              'byElementKind': by(rows, lambda row: [row['elementKind']]),
              'byClass': by(rows, lambda row: row['classes']),
              'byDifficulty': by(rows, lambda row: [row['difficulty']]),
              'componentDiagnostics': ablations,
              'correspondenceControls': {'count': len(correspondence), 'exact': sum(
                  row['expectedCorrespondence'] == row['correspondence'] for row in correspondence)},
              'documentaryModelControls': audited_models, 'calculationOracle': audit_numbers(index, lock),
              'integrationContracts': trace_checks, 'regressions': regressions,
              'discovery': workload['discovery'],
              'limitations': ['baseline archived carrier only', 'linguistic labels reused by documentary stages',
                              'no working-status gold', 'preposition and affix scopes lack registered development families'],
              'independentTestUsed': False}
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
