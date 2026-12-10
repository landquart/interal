#!/usr/bin/env python3
"""Replay the actual 2016 tar publisher selection against the accessible OPUS ZIP.
The ZIP's first document per directory is not the publisher's selection.
Never migrate frequencies based on a partial match or on surface counts alone.
"""
import argparse, gzip, json, zipfile, unittest
from pathlib import Path
from inspect_opus import RemoteZip, records, need, J, BASE
from replay_opus import published, surface_pass, gz_write, write, sha
from publisher_selection_2016 import LOCK

MANIFEST = {
    'en': 'f768e48865f61a7b34f863f08329797074060981954c2e2754227cf5e13158b2',
    'es': 'f6fad4fb0f980ab88c2f556cd87ecbc196b8a9d984b31e5b4cdce3deaee8d419',
    'it': '558b57665649c60ef45f73c009f9a0740fba1bb4a4f1734b8b8d6839ac53346f',
}
ARCHIVE = {
    'en': (19047218851, '"e6ce242179d805cd4edbb8aa8e41449c"'),
    'es': (10364456948, '"c6db790476373a45dab1c8d2d2da0ac7"'),
    'it': (4587824324, '"6df467405b22819ab03443711b8d1882"'),
}

def select_exact(rows, archive_rows):
    """Match exact document paths, without fallback, fuzzy matching or replacement."""
    by = {r['relative']: r for r in archive_rows}
    need(len(by) == len(archive_rows), 'duplicate archive identity')
    ids = [r['relative'] for r in rows]
    need(len(set(ids)) == len(ids), 'duplicate publisher identity')
    need(len({p.rpartition('/')[0] for p in ids}) == len(ids), 'duplicate publisher directory')
    matched = [by[p] for p in ids if p in by]
    missing = [r for r in rows if r['relative'] not in by]
    need(len(matched) + len(missing) == len(rows), 'selection conservation')
    return matched, missing

def load_selection(root, lang):
    p = root / 'publisher-selection.jsonl.gz'
    receipt = json.loads((root / 'receipt.json').read_text())
    blob, n = LOCK[lang]
    need(sha(p) == MANIFEST[lang] == receipt['selection_sha256'], 'locked publisher selection')
    need((receipt['year'], receipt['language'], receipt['log_git_blob'], receipt['selected_documents'])
         == (2016, lang, blob, n), 'publisher receipt identity')
    with gzip.open(p, 'rt', encoding='utf8') as f:
        rows = [json.loads(line) for line in f]
    need(len(rows) == n, 'publisher document count')
    for r in rows:
        need(r['original_path'] == f"OpenSubtitles2016/xml/{lang}/{r['relative']}.gz",
             'exact publisher path')
    return rows

def audit(a):
    rows = load_selection(a.selection, a.language)
    expected_size, expected_etag = ARCHIVE[a.language]
    url = f'{BASE}/v2016/xml/{a.language}.zip'
    a.out.mkdir(parents=True, exist_ok=False)
    if a.raw is None:
        source = RemoteZip(url)
        need((source.length, source.etag) == (expected_size, expected_etag), 'locked archive metadata')
        need(a.inventory_only, 'remote archive allowed only for central-directory inventory')
    else:
        source = a.raw
        need(source.stat().st_size == expected_size, 'locked archive size')
        # A local download is accepted only with metadata from its HTTP response.
        need(a.headers is not None, 'download response headers required')
        etags = [line.partition(':')[2].strip() for line in a.headers.read_text(encoding='latin1').splitlines()
                 if line.lower().startswith('etag:')]
        need(etags and etags[-1] == expected_etag, 'locked archive ETag')
    report = dict(year=2016, language=a.language, publisher_selection_sha256=MANIFEST[a.language],
                  archive_url=url, archive_bytes=expected_size, archive_etag=expected_etag,
                  selected_documents=len(rows), full_published_surface_count_parity_verified=False,
                  actual_lexical_IPM_certified=False, sense_IPM_certified=False, production_changed=False)
    with zipfile.ZipFile(source) as z:
        matched, missing = select_exact(rows, records(z, a.language))
        report.update(matched_documents=len(matched), missing_documents=len(missing),
                      matched_compressed_bytes=sum(r['compressed'] for r in matched),
                      archive_membership_verified=not missing)
        gz_write(a.out/'exact-selection-plan.jsonl.gz', matched)
        gz_write(a.out/'missing-publisher-documents.jsonl.gz', missing)
        report['plan_sha256'] = sha(a.out/'exact-selection-plan.jsonl.gz')
        report['state'] = 'publisher_documents_missing' if missing else 'exact_document_membership_only'
        if not missing and not a.inventory_only:
            need(a.frequency is not None, 'locked frequency vector required')
            a.year = 2016
            wanted, denominator = published(a)
            counts, total, malformed = surface_pass(z, matched, wanted)
            diff = [dict(surface=w, expected=n, replayed=counts[w], difference=counts[w]-n)
                    for w,n in wanted.items() if counts[w] != n]
            gz_write(a.out/'surface-parity-disagreements.jsonl.gz', diff)
            report.update(frequency_sha256=sha(a.frequency), source_archive_sha256=sha(a.raw),
                          eligible_count=denominator, replayed_eligible_count=sum(counts.values()),
                          all_raw_tokens=total, malformed_raw_documents=malformed,
                          mismatched_surface_rows=len(diff),
                          absolute_count_error=sum(abs(r['difference']) for r in diff),
                          full_published_surface_count_parity_verified=not diff,
                          state='exact_surface_parity_context_not_certified' if not diff else 'surface_parity_failed')
    write(a.out/'receipt.json', report)
    print(J({k:v for k,v in report.items() if k != 'malformed_raw_documents'}), flush=True)

class SelectionTests(unittest.TestCase):
    def test_publisher_not_first(self):
        rows = [{'relative':'2000/1/second.xml'}]
        archive = [{'relative':'2000/1/first.xml'}, {'relative':'2000/1/second.xml'}]
        self.assertEqual(select_exact(rows, archive), ([archive[1]], []))
    def test_missing_no_substitution(self):
        rows = [{'relative':'2000/1/second.xml'}]
        self.assertEqual(select_exact(rows, [{'relative':'2000/1/first.xml'}]), ([], rows))
    def test_order_and_identity(self):
        rows = [{'relative':'2001/2/b.xml'}, {'relative':'2000/1/a.xml'}]
        self.assertEqual(select_exact(rows, list(reversed(rows))), (rows, []))
    def test_duplicate_rejected(self):
        rows = [{'relative':'2000/1/a.xml'}]
        with self.assertRaises(ValueError): select_exact(rows+rows, rows)
        with self.assertRaises(ValueError): select_exact(rows, rows+rows)
        with self.assertRaises(ValueError): select_exact(rows+[{'relative':'2000/1/b.xml'}], rows)

if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--self-test']:
        unittest.main(argv=[sys.argv[0]])
    else:
        p = argparse.ArgumentParser(description=__doc__)
        p.add_argument('--language', choices=tuple(LOCK), required=True)
        for k in ('selection','out'): p.add_argument('--'+k, type=Path, required=True)
        for k in ('raw','headers','frequency'): p.add_argument('--'+k, type=Path)
        p.add_argument('--inventory-only', action='store_true')
        audit(p.parse_args())
