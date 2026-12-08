"""Replay exact documentary review scopes on immutable V181, without index writes."""
import hashlib, gzip, json, collections, pathlib, sys
def sha(data): return hashlib.sha256(data).hexdigest()
def load(path):
    data = pathlib.Path(path).read_bytes()
    if data.startswith(b'\x1f\x8b'): data = gzip.decompress(data)
    return [json.loads(line) for line in data.splitlines()]
def indexkey(x):
    return x['family'], x['census_key'], tuple(x['source'] if 'source' in x else x['slot']['source'])
def require(ok, message):
    if not ok: raise ValueError(message)
def main(queue, d1, d2, extension, out):
    pinned = {queue:'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
              d1:'817a65cfeb909bda065ee56bd06327edbde6071f66cfb7607b44a14170411025',
              d2:'d8f4dee1000593346933e47abd4edc6028f688a4e5de90a4c509a15963393fc5'}
    for name, digest in pinned.items():
        require(sha(pathlib.Path(name).read_bytes()) == digest, f'unexpected SHA-256: {name}')
    q = load(queue); original = {indexkey(x): x for x in q}
    require(len(original) == len(q) == 551, 'scope census')
    d1rows = load(d1); d2rows = [x for x in load(d2) if x['research_status']=='documented_model_reference']
    require((len(d1rows), len(d2rows))==(67,2), 'prior documentary counts')
    selected = {}; new = load(extension)
    for x in d1rows + d2rows + new:
        k = indexkey(x)
        require(k not in selected and k in original, 'duplicate or unknown exact scope')
        current = original[k]
        require(current['reference'] == x['reference'] and current['language'] == x['language'] and
                current['slot']['status'] == 'undecided' and not current['slot']['holds'], 'protected or mismatched scope')
        if x in new:
            require(not x['canonical_changes'] and x['source_urls'] and
                    all(url.startswith('https://') for url in x['source_urls']), 'non-documentary extension')
            disposition = x.get('evidence_status', 'documentary_formation_only')
            if disposition == 'documentary_distinct_etymon_only':
                require(x['model_reference'] is None and x.get('attested_etymon') and x.get('family_etymon') and
                        x['attested_etymon'] != x['family_etymon'] and len(x['source_urls']) >= 2, 'distinct-etymon proof')
            else:
                require(disposition == 'documentary_formation_only' and isinstance(x['model_reference'], str) and
                        x['model_reference'].startswith('stage643:model:'+x['family'].split(':')[-1]+':'+x['language']+':'),
                        'family model reference')
        selected[k] = x
    residual = [x for x in q if indexkey(x) not in selected]
    encode = lambda rows: ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',',':'))+'\n' for x in rows).encode()
    residual_data = encode(residual)
    receipt = {'canonical_changes':False,'original_scopes':len(q),'prior_documentary_scopes':len(d1rows)+len(d2rows),
               'new_documentary_scopes':len(new),'cumulative_documentary_scopes':len(selected),'residual_scopes':len(residual),
               'residual_by_language':dict(collections.Counter(x['language'] for x in residual)),
               'extension_sha256':sha(pathlib.Path(extension).read_bytes()), 'residual_jsonl_sha256':sha(residual_data)}
    dst = pathlib.Path(out); dst.mkdir(exist_ok=False)
    (dst/'receipt.json').write_bytes(encode([receipt]))
    print(receipt)
if __name__ == '__main__': main(*sys.argv[1:])
