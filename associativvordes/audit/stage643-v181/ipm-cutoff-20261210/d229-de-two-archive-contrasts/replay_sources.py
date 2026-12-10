"""Re-read both whole pinned gzip files and re-extract each exact cited line."""
import gzip,hashlib,json,sys
from pathlib import Path
locks=json.loads(Path(__file__).with_name('locks.json').read_text())['source_witnesses']
assert len(sys.argv)==3
for fn,d in zip(sys.argv[1:],locks,strict=True):
    with open(fn,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==d['sha256'],fn
    want={r['line']:r for r in d['heads']};seen=set()
    with gzip.open(fn,'rb') as f:
        for i,b in enumerate(f,1):
            if i not in want:continue
            j=json.loads(b);r=want[i]
            assert j.get('lang_code')=='de'
            rec=dict(line=i,sha256=hashlib.sha256(b).hexdigest(),word=j['word'],pos=j.get('pos'), etymology_text=j.get('etymology_text'),etymology_texts=j.get('etymology_texts'), senses=[dict(glosses=a.get('glosses') or a.get('raw_glosses'),form_of=a.get('form_of'),alt_of=a.get('alt_of')) for a in j.get('senses',[])])
            assert rec==r,(fn,i)
            seen.add(i)
    assert i==d['line_count'] and seen==set(want)
    print(f"{d['sha256']} {i} lines, {len(seen)} exact cited rows verified")
