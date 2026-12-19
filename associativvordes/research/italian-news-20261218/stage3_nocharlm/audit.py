"""Recount all blocks without the verification cache after packaging."""
from verify import inspect, j, Path, Counter
import multiprocessing as mp

def check(pair):
    i, spec = pair
    item = inspect(i, spec)
    assert not item['flags'], (i, item['flags'][:5])
    return item

if __name__ == '__main__':
    totals, tags = Counter(), Counter()
    items = j.loads(Path('manifest.json').read_bytes())
    identical = []
    with mp.Pool(7) as pool:
        for i, item in enumerate(pool.imap(check, enumerate(items), chunksize=8)):
            totals.update(item['count'])
            tags.update(item['pos'])
            identical.append([i, item['sha256']])
            if i % 500 == 0:
                print(i, flush=True)
    report = j.loads(Path('progress.json').read_bytes())
    assert report['stats'] == totals and report['pos'] == tags
    assert j.loads(Path('verified.json').read_bytes()) == identical
    assert len(items) == 4849 and totals['input_words'] == 49022473
    print('OK', totals, flush=True)
