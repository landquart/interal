#!/usr/bin/env python3
"""Investigate only discrepancies after D351, never promote unverified matches."""
import argparse, collections, hashlib, json, lzma, pathlib, re, unicodedata, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = 'https://raw.githubusercontent.com/ssharoff/ssharoff.github.io/master/frqc/ru/'
SOURCES = {
    'rnc': ('rnc-orig.out.lpos-clean2-biwt.tsv.xz', '5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827'),
    'ruwac': ('ruwac.out.gz.lpos-clean2-biwt.tsv.xz', '200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6'),
}
def norm(s):
    return unicodedata.normalize('NFC', s.strip().lower())

def d351_head(s):
    return re.sub(r'_[a-zа-я]+$', '', norm(s))

def variants(s):
    s = unicodedata.normalize('NFKC', s).casefold().strip().replace('ё', 'е')
    s = re.sub(r'[\u2010-\u2015\u2212\u00ad]', '-', s)
    s = re.sub(r'[\s-]+', ' ', s).strip()
    return s

def run(out):
    evidence = json.loads((ROOT / 'associativvordes/audit/experimental-index/ipm-source-repair-results/d344-original-list-forensics-20261211.json').read_text())
    reports = []
    for src in evidence['reports']:
        name = src['name']
        if name not in SOURCES:
            continue
        filename, expected = SOURCES[name]
        with urllib.request.urlopen(BASE + filename, timeout=90) as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'{name}: source-lock mismatch')
        rows = [r.split('\t') for r in lzma.decompress(data).decode('utf-8-sig').splitlines() if r.strip()]
        assert all(len(r) == 5 for r in rows)
        pos_counts = collections.Counter()
        df_counts = collections.Counter()
        exact = set()
        # Index only normalized keys relevant to the discrepancy, avoiding a large duplicate index.
        for r in rows:
            h = norm(r[0])
            exact.update((h, d351_head(h)))
            if '_' in h:
                pos_counts[h.rsplit('_', 1)[1]] += 1
            df_counts[int(r[4])] += 1
        saved = {norm(k): v for entry in json.loads((ROOT / src['source_path']).read_text()).values() for k,v in entry.items()}
        missing = {k:v for k,v in saved.items() if k not in exact}
        targets = {t['lexeme_id']: sorted({norm(t['recorded_word']), *(norm(x[0]) for x in t.get('registered_head_lookups', []))}) for t in src['results']}
        target_keys = {variants(k) for ks in targets.values() for k in ks} | {variants(k) for k in missing}
        candidates = collections.defaultdict(list)
        for i,r in enumerate(rows,1):
            h = norm(r[0])
            # Both D351 and extended POS-suffix parsing are diagnostics, not automatic mappings.
            heads = {h, d351_head(h)}
            if '_' in h:
                heads.add(h.rsplit('_',1)[0])
            for k in {variants(h) for h in heads} & target_keys:
                candidates[k].append({'line':i,'raw':r})
        unmatched = [{'key':k,'saved_ipm':v,'diagnostic_matches':candidates.get(variants(k),[])} for k,v in sorted(missing.items())]
        residuals = []
        for lid, keys in targets.items():
            matches = {r['line']:r for k in keys for r in candidates.get(variants(k),[])}
            if matches:
                residuals.append({'lexeme_id':lid,'keys':keys,'diagnostic_matches':list(matches.values())})
        report = {'source':name,'sha256':expected,'rows':len(rows),'saved_keys':len(saved),'d351_unmatched_saved_keys':len(missing),'unmatched_with_normalized_candidates':sum(bool(x['diagnostic_matches']) for x in unmatched),'unmatched_saved_keys':unmatched,'residual_targets':len(targets),'residual_targets_with_normalized_candidates':len(residuals),'residual_candidates':residuals,'pos_counts':dict(pos_counts),'min_document_frequency':min(df_counts),'document_frequency_histogram_0_to_20':{str(i):df_counts[i] for i in range(21)},'exact_ipm_promoted':0}
        reports.append(report)
        print(json.dumps({k:v for k,v in report.items() if k not in ('unmatched_saved_keys','pos_counts')},ensure_ascii=False),flush=True)
        for x in unmatched:
            print(json.dumps({'source':name,**x},ensure_ascii=False),flush=True)
    out.write_text(json.dumps({'checkpoint':'D353','reports':reports,'source_lists_changed':False,'index_changed':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=pathlib.Path, required=True)
    run(p.parse_args().output)
