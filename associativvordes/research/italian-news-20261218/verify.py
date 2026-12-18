"""Run after check.py. Independently validate span references and frequency totals."""
import json,re,sys,csv,collections
from pathlib import Path
p=Path(sys.argv[1])
stats=json.loads((p/'stats.json').read_text())
total=sum(d['words'] for d in stats.values())
refs=collections.defaultdict(list)
def normalize(s):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFC',s).lower().split()).replace('’',"'")
for line in (p/'corpus.jsonl').open(encoding='utf8'):
    if '"exclude":' in line:
        d=json.loads(line)
        for start,end,prev in d['exclude']:
            refs[prev].append(normalize(d['text'][start:end]))
assert sum(map(len,refs.values()))==sum(s['repeated_passages'] for s in stats.values())
for line in (p/'corpus.jsonl').open(encoding='utf8'):
    key=line.split('"',4)[3]
    if key in refs:
        t=normalize(json.loads(line)['text'])
        for phrase in refs.pop(key):
            assert phrase in t,(key,phrase)
assert not refs
print('Passages verified',flush=True)
acc=0; last=total;seen=set()
with (p/'forms.tsv').open(encoding='utf8') as f:
    for row in csv.DictReader(f,delimiter='\t'):
        n=int(row['count'])
        assert 0<n<=last and row['form'] not in seen
        assert abs(float(row['ipm'])-n*1e6/total)<0.000000501
        seen.add(row['form']);acc+=n;last=n
assert acc==total
with (p/'clean.txt').open(encoding='utf8') as f:
    assert sum(1 for line in f)==sum(s['rows']-s['zero_weight'] for s in stats.values())
print('OK',acc,len(seen))
