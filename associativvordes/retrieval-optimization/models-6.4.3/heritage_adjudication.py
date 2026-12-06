"""Exact stage 6.4.3 heritage adjudication; separate counterfactual branches.
No change to the original owner decision or frequency. A scenario is not a
unique historical certification; its representatives must not be published
as globally certified. The original conflict remains the default replay.
"""
import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path

LOCK = '71023b6ea87fccc79ece143b042411f58de38470ab9911c3ee30d0dec8115e89'
SCOPE = 'stage64:confirmed-membership:402d3cae291156a6558508bd3bf33233abc5ef51fb7932854d6680c605a77156'
IDENTITY = ('et11:membership:5304', 'et11:lexeme:5304', 'et11:sense:5304', 'et11:family:hered', 'fr', 'héritage')
MODELS = {'preferred': ('stage643:model:hered:fr:latin-pivot:hereditare', '-itare:denominal_verb'),
          'alternative': ('stage643:model:hered:fr:latin-pivot:hereditas', '-itas')}
EVIDENCE = [
    {'source': 'Académie française, 9e édition', 'url': 'https://www.dictionnaire-academie.fr/article/A9H0542', 'locator': 'HÉRITAGE, étymologie', 'claim': 'French noun derived from hériter.', 'role': 'preferred'},
    {'source': 'Merriam-Webster', 'url': 'https://www.merriam-webster.com/dictionary/heritage', 'locator': 'Word History / Etymology, first sentence and Note', 'claim': 'Anglo-French heriter + -age; Late Latin hereditare from hered-/heres + -itare. The note questions the origin of the verb suffix and discusses hereditary analogy.', 'role': 'preferred_with_caveat'},
    {'source': 'Gaffiot, Dictionnaire illustré latin-français', 'url': 'https://fr.wikisource.org/wiki/Page:Gaffiot_-_Dictionnaire_illustr%C3%A9_Latin-Fran%C3%A7ais.djvu/750', 'locator': 'heredito, are (heres); hereditarius (hereditas)', 'claim': 'Explicitly distinguishes the bases heres and hereditas.', 'role': 'preferred'},
    {'source': 'Anglo-Norman Dictionary', 'url': 'https://anglo-norman.net/entry/heritage', 'locator': 'heritage c.1141; FEW 4,410a; DEAF eriter', 'claim': 'Early inheritance sense; cross-references the verbal branch. Cross-references are not independent derivational proofs.', 'role': 'corroborating_locator'},
    {'source': 'TLFi', 'url': 'https://www.cnrtl.fr/etymologie/h%C3%A9ritage', 'locator': 'Étymologie, final sentence', 'claim': 'Derives the noun from héritier with -age.', 'role': 'alternative'},
    {'source': 'TLFi', 'url': 'https://www.cnrtl.fr/etymologie/heriter', 'locator': 'Étymologie, final paragraph', 'claim': 'Derives Latin hereditare from heres, noting the French reshaping on erité.', 'role': 'preferred_latin'},
    {'source': 'Lewis & Short (frozen prior evidence)', 'url': 'https://atlas.perseus.tufts.edu/dictionaries/entry/urn:cite2:scaife-viewer:dictionary-entries.atlas_v1:Lat.ls.perseus-eng2-n20522/', 'locator': 'n20522 hereditarius; n20523 hereditas; n20524 heredito', 'claim': 'The adjective is derived from hereditas; the prior locked excerpt for heredito reads id. after hereditas, a competing Latin-base interpretation that is not erased.', 'role': 'alternative_latin_caveat'},
]

def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOCK:
        raise ValueError('owner review source lock mismatch')
    return [json.loads(line) for line in gzip.decompress(raw).splitlines()]

def adjudicate(rows, scenario):
    if scenario not in MODELS:
        raise ValueError('invalid scenario')
    if len(rows) != 39 or len({r['scope'] for r in rows}) != 39:
        raise ValueError('owner queue identity')
    matches = [r for r in rows if r['scope'] == SCOPE]
    if len(matches) != 1:
        raise ValueError('missing exact scope')
    old = matches[0]
    keys = ('archive_membership_id', 'lexeme', 'sense', 'family', 'language', 'word')
    if tuple(old[k] for k in keys) != IDENTITY or old['review_status'] != 'reviewed_source_disagreement' or old['documented_model'] is not None or old['first_component_proven'] or old['owner_decision']['status'] != 'eligible':
        raise ValueError('unexpected source state')
    if {(x['model'], x['component']) for x in old['alternative_models']} != set(MODELS.values()):
        raise ValueError('alternative model drift')
    if sum(not r['first_component_proven'] for r in rows) != 1:
        raise ValueError('unexpected additional conflict')
    model, component = MODELS[scenario]
    out = copy.deepcopy(rows)
    row = next(r for r in out if r['scope'] == SCOPE)
    row.update(documented_model=model, documented_first_component=component,
               first_component_proven=True, review_status='documented',
               global_certified=False, heritage_scenario=scenario,
               scenario_only=True, unique_historical_branch_certified=False,
               original_review_status=old['review_status'],
               adjudication_evidence=copy.deepcopy(EVIDENCE),
               chain=('heres/heredis → hereditare → hériter → héritage' if scenario == 'preferred' else 'heres/heredis → hereditas → hereditarius → héritier → héritage'))
    return out

def decision(rows):
    a, b = (adjudicate(rows, s) for s in MODELS)
    x, y = (next(r for r in rr if r['scope'] == SCOPE) for rr in (a, b))
    return {'schema': 'stage643-heritage-adjudication/1', 'scope': SCOPE,
            'identity': list(IDENTITY), 'source_delta_sha256': LOCK,
            'status': 'documentary_adjudication_preferred_with_retained_alternative',
            'preferred_model': x['documented_model'], 'alternative_model': y['documented_model'],
            'F': x['frequency_F'], 'unique_historical_branch_certified': False,
            'global_certified': False, 'membership_changed': False,
            'frequency_changed': False, 'production_changed': False,
            'evidence': EVIDENCE}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--delta', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    rows = load(args.delta)
    result = decision(rows)
    args.out.mkdir(parents=True, exist_ok=False)
    for scenario in MODELS:
        encoded = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n' for r in adjudicate(rows, scenario)).encode()
        (args.out/(scenario+'.jsonl.gz')).write_bytes(gzip.compress(encoded, mtime=0))
    (args.out/'decision.json').write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)+'\n')

if __name__ == '__main__':
    main()
