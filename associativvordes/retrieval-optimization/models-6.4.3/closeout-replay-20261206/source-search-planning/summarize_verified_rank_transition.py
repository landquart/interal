"""Show exact, separate rank transitions using independently validated model audits."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read_rank(directory):
    receipt = json.loads((directory / 'receipt.json').read_text())
    path = directory / 'model-audit.jsonl.gz'
    h = digest(path)
    if h != receipt['output_sha256'][path.name]:
        raise ValueError('rank audit changed since verification')
    with gzip.open(path, 'rt') as f:
        rows = list(map(json.loads, f))
    by_id = {r['model']: r for r in rows}
    if set(by_id) != {r['model'] for r in rows} or len(by_id) != len(rows):
        raise ValueError('duplicate audited model')
    return receipt, h, by_id


def summarize(before, after):
    br, bh, b = read_rank(before)
    ar, ah, a = read_rank(after)
    if set(b) != set(a):
        raise ValueError('transition is not on the same canonical model set')
    outside = []
    new_leaders = []
    for model in sorted(b):
        old, new = b[model], a[model]
        if (old['family'], old['language']) != (new['family'], new['language']):
            raise ValueError('canonical model identity changed')
        before_open = dict(old['outside_open'])
        after_bounded = dict(new['outside_bounded'])
        for key in sorted(before_open.keys() & after_bounded.keys()):
            hi = after_bounded[key]
            if hi > before_open[key] or not hi < new['finite_F'][0]:
                raise ValueError('outside proof is not a strict compatible bound')
            outside.append(dict(model=model, language=new['language'], key=key, upper_F=hi, lower_F=new['finite_F'][0]))
        if not old['admitted_finite_winner'] and new['admitted_finite_winner']:
            new_leaders.append(dict(model=model, lexeme=new['admitted_finite_winner'], language=new['language']))
    return dict(schema='stage643-exact-finite-rank-transition/1',
                baseline_index_sha256=br['inputs']['index'], new_index_sha256=ar['inputs']['index'],
                before_rank_audit_sha256=bh, after_rank_audit_sha256=ah,
                strictly_bounded_observed_outside_rows=outside,
                affected_outside_models=len({r['model'] for r in outside}),
                new_admitted_finite_leaders=new_leaders,
                internal_open_comparisons=[br['counts']['open_comparisons'], ar['counts']['open_comparisons']],
                global_certified=[br['counts']['globally_certified'], ar['counts']['globally_certified']],
                do_not_add_internal_and_outside_as_unique_lexemes=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('before', 'after', 'out'):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    a.out.write_text(json.dumps(summarize(a.before, a.after), ensure_ascii=False, sort_keys=True, indent=2) + '\n')
