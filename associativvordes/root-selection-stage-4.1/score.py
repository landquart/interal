"""Compare exact scoped outcomes with the stage 3.3 alternative-analysis oracle."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'evaluation-stage-3.3'))
from reference import alternative_analysis  # noqa: E402


def evaluate(dataset):
    """Check finite control assertions. Unknown predictions remain visible."""
    scores = {}
    for channel in dataset['channels']:
        counts = {}
        for row in dataset['details']:
            for field, expected in row['expected'].items():
                actual = row['predictions'][channel].get(field)
                prediction = None if actual in (None, '', 'undetermined') and expected != actual else [actual]
                case = alternative_analysis(
                    prediction, [{'id': row['id'], 'atoms': [expected]}], exhaustive=True,
                )
                fields = counts.setdefault(row['frame'], {})
                outcomes = fields.setdefault(field, Counter())
                outcomes[case['status']] += 1
        scores[channel] = counts
    return scores


if __name__ == '__main__':
    print(json.dumps(evaluate(json.load(sys.stdin)), ensure_ascii=False, sort_keys=True))
