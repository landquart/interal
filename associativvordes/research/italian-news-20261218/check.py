"""Verify merged records, export a UTF-8 corpus and observed form counts."""
import csv, json, re, sys, collections
from pathlib import Path
base=Path(sys.argv[1])
stats=json.loads((base/'stats.json').read_text())
words=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
ids=set(); totals=collections.Counter(); counts=collections.Counter()
with (base/'clean.txt').open('w',encoding='utf8') as out:
    for line in (base/'corpus.jsonl').open(encoding='utf8'):
        r=json.loads(line); key=r['id']; text=r['text']
        assert key not in ids
        ids.add(key)
        parts=[]; i=0
        for a,b,other in r.get('exclude',[]):
            assert i<=a<b<=len(text) and other in ids
            parts.append(text[i:a]);i=b
        parts.append(text[i:])
        clean=' '.join(' '.join(parts).split())
        forms=[w.lower() for w in words.findall(clean)]
        assert len(forms)==r['words'], (key,len(forms),r['words'])
        counts.update(forms);totals[key[0]]+=len(forms)
        if forms:out.write(clean+'\n')
assert len(ids)==sum(s['rows'] for s in stats.values())
for line in (base/'duplicates.jsonl').open(encoding='utf8'):
    r=json.loads(line)
    assert r['duplicate_of'] in ids and r['id'] not in ids
    ids.add(r['id'])
assert len(ids)==1128366
assert totals=={s[0].upper():d['words'] for s,d in stats.items()}
total=sum(totals.values())
assert total==sum(counts.values())
with (base/'forms.tsv').open('w',encoding='utf8') as f:
    f.write('form\tcount\tipm\n')
    for item,c in sorted(counts.items(),key=lambda x:(-x[1],x[0])):
        f.write(f'{item}\t{c}\t{c*1000000/total:.6f}\n')
print(total,len(counts),totals)
