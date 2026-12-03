"""Rebind one CORPES noun/POS observation, not a representative certificate."""
import argparse, gzip, hashlib, json, math, sqlite3, subprocess
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HEAD = '22f6ca9f42f0aa767d9aa996abe39d841bfc007f'
SCOPE = 'et11:membership:1824'
WORD = 'unanimidad'
SOURCE = 'es/corpes_xxi.lemma.cleaned_ipm6.json'
WEIGHT = {'normative': .3, 'mixed': .1, 'subtitles': .3, 'web': .3}
LEXICON = 'https://dle.rae.es/unanimidad'

def read(path):
    return json.loads(path.read_text())

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def select(path, hash_expected, predicate):
    data = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(data).hexdigest() == hash_expected, path
    row, = (r for b in data.splitlines() if predicate(r := json.loads(b)))
    return row

def run(work, replay):
    repo = work.parent/'interal641/repo'
    assert subprocess.check_output(['git', '-C', str(repo), 'rev-parse', HEAD], text=True).strip() == HEAD
    base = work.parent/'interal641/snapshot/base.sqlite'
    assert digest(base) == 'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    lock = repo/'associativvordes/frequency-stage-4.7/source-lock.json'
    assert digest(lock) == 'd1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
    cfg = {r['id']:r for r in read(lock)['sources'] if r['language'] == 'es'}
    agreed = repo/'associativvordes/frequency lists'/SOURCE
    assert digest(agreed) == cfg[SOURCE]['sha256']
    typed_rc = read(work/'corpes-original-lemma-pos-receipt.json')
    assert typed_rc['original_sha256'] == '16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb'
    typed = select(work/'corpes-original-lemma-pos-scopes.jsonl.gz',
        '91166ccb68bafe84e21d080d0d0e408781c69fb773f2ef389ca09299dc401ecc',
        lambda r: r['archive_id']=='1824')
    assert (typed['word'],typed['grammatical_code'],typed['source_status'],typed['approved_source_id']) == (WORD,'N','reconciled_labeled_lemma_POS',SOURCE)
    source_ipm = Decimal(typed['positive_lemma_POS_ipm'])
    assert source_ipm == Decimal('10.233116')
    assert typed['exact_POS_loci'] == [[600977,'N',1884,'10.233116','5700']]
    # DLE article independently inspected: one noun entry, one nominal
    # definition; por unanimidad is listed independently as an adv. locution.
    # This is lexical scope evidence, not in-context corpus tag validation.
    raw_scope = work/'unanimus-one-mind-compound-recipients.jsonl.gz'
    scope = select(raw_scope, 'fe912f57343863b9f878d98997c7e09f4b4d89bc2d21eefd48c1f6b6f65450f8', lambda r:r['archive_id']==SCOPE)
    assert (scope['word'],scope['exact_archive_POS'],scope['lexeme'],scope['sense'],scope['family']) == (
        WORD,'noun',typed['lexeme_id'],typed['sense_id'],typed['family'])
    pending = select(replay/'archived-group-blockers.jsonl.gz',
        '8ccbdedfd0ba4180698ee0313d412c898ea01bdd089155733cba454f95527c60',
        lambda r:SCOPE in r['scopes_awaiting_typed_frequency_proof'])
    assert scope['stable_model'] in pending['model_keys'] and pending['open_inventory']
    with sqlite3.connect(base.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        raw, = db.execute("SELECT payload FROM spelling_frequency WHERE language='es' AND word=? AND mode='exact'",(WORD,)).fetchone()
    raw = json.loads(raw)
    assert {ob['source'] for ob in raw['observations']} == set(cfg)
    total_approved = sum((values.get(WORD, Decimal(0)) for values in json.loads(agreed.read_text(),parse_float=Decimal).values()),Decimal(0))
    assert total_approved == source_ipm
    categories = defaultdict(list)
    obs = []
    for ob in raw['observations']:
        sid = ob['source']
        assert all(hit['match']=='exact' and hit['spelling']==WORD for hit in ob['hits'])
        high = ob['upper_IPM']
        assert high is not None
        low = 0
        if sid == SOURCE:
            assert Decimal(str(high))==source_ipm
            low=float(source_ipm)
        categories[cfg[sid]['category']].append((low,high))
        obs.append(dict(source=sid,ipm=[low,high],kind='typed_lexeme_POS' if sid==SOURCE else 'unallocated_spelling_ceiling',exact_spelling_loci=ob['hits']))
    denom=math.fsum(WEIGHT[c] for c in categories)
    def score(i): return min(100,100*math.log1p(i)/math.log(301))
    def weighted(j,f):
        return math.fsum(WEIGHT[c]/denom*f(math.fsum(v[j] for v in rows)/len(rows)) for c,rows in categories.items())
    F=[weighted(0,score),weighted(1,score)]
    assert 0<F[0]<F[1] and math.isclose(F[1],raw['F'][1],rel_tol=1e-12)
    return dict(schema='stream7-exact-source-lexical-lane/1',head=HEAD,
        scope=SCOPE,language='es',family=scope['family'],lexeme=scope['lexeme'],sense=scope['sense'],word=WORD,
        first_component=scope['first_component'],model=scope['stable_model'],
        F=F,weighted_ipm=[weighted(0,float),weighted(1,float)],ipm_by_source=obs,
        typed_exact_source_locators={SOURCE:[float(source_ipm),typed['exact_POS_loci'],typed_rc['original_source']]},
        dictionary_reference=LEXICON,scope_basis='one current nominal head; separate adverbial multiword locution; exact noun POS in locked aggregate',
        source_validation='replayed signed-off typed observation with pinned original-source receipt; live TSV unavailable (403)',
        rank_guard='unánime still pending; remaining sibling/outsider frontier and full horizon not independently closed',
        no_specific_sense_frequency_allocated=True,global_candidate_inventory_closed=False,
        whole_F_is_exact=False,final_representative=None,production_changed=False,independent_labels_used=False)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--work',type=Path,default=Path(__file__).parent)
    p.add_argument('--replay',type=Path,default=Path('/tmp/interal-eight-replay'))
    a=p.parse_args()
    print(json.dumps(run(a.work.resolve(),a.replay.resolve()),ensure_ascii=False,indent=2,sort_keys=True))
