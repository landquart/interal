#!/usr/bin/env python3
"""Verify immutable public editions, plus authorized local dictionary cache if installed."""
import argparse,json,hashlib,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from restore_v37_specialist_sources import get,sha
p=argparse.ArgumentParser();p.add_argument('scope',type=Path);a=p.parse_args()
folder=a.scope/'source';folder.mkdir(exist_ok=True)
rows=json.loads((a.scope/'primary-source-recovery-list.json').read_bytes())
extensions=json.loads((a.scope/'primary-source-extraction-replay.json').read_bytes())
with ThreadPoolExecutor(max_workers=5) as pool:
    status=list(pool.map(lambda q:get(folder,q['file'],q['url'],q['sha256'],q['byte_range']),rows))
for x in status: print(*x,sep='\t')
if any(s not in ('verified','restored') for _,s in status):raise SystemExit(2)
for q in extensions:
    source=folder/q['raw'];out=folder/q['output']
    if out.exists() and sha(out)==q['output_sha256']:continue
    b=source.read_bytes()
    if b.startswith(b'%PDF'):b=subprocess.check_output(['pdftotext','-layout',str(source),'-'])
    if hashlib.sha256(b).hexdigest()!=q['output_sha256']:raise ValueError('published PDF text extraction drift: '+q['output'])
    tmp=out.with_suffix('.next');tmp.write_bytes(b);tmp.replace(out)
    print(q['output'],'restored',sep='\t')
