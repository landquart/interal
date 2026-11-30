"""Validate the public calculation controls with the stage 3.3/3.4 oracle."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / part) for part in ('evaluation-stage-3.4', 'evaluation-stage-3.3')]
from methodology import check_trace


def main():
    trace = json.loads(Path(sys.argv[1]).read_text())
    checks = check_trace(trace)
    result = Counter(check['status'] for check in checks)
    summary = {
        'scope': 'explicit calculation fixtures',
        'catalogReadings': len(trace['catalog']),
        'selectedReadings': len(trace['calculation_sample']),
        'repeatedModels': len(trace['calculation_sample']) - len({row['model_id'] for row in trace['calculation_sample']}),
        'representatives': sum(check['check'] == 'representative_choice' and check['status'] == 'pass' for check in checks),
        'rankingRoutesPassed': sum(check['check'] == 'ranking' and check['status'] == 'pass' for check in checks),
        'checks': dict(result),
    }
    if result['failed'] or summary['rankingRoutesPassed'] != 2 or summary['repeatedModels']:
        raise AssertionError(checks)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
