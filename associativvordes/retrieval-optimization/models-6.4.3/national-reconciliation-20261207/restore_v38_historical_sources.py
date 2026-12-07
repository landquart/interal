#!/usr/bin/env python3
"""Public original source recovery, fail closed on actual byte differences."""
import argparse,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from restore_v37_specialist_sources import get
p=argparse.ArgumentParser();p.add_argument('scope',type=Path);a=p.parse_args()
folder=a.scope/'source';folder.mkdir(exist_ok=True)
rows=json.loads((a.scope/'primary-source-recovery-list.json').read_bytes())
with ThreadPoolExecutor(max_workers=5) as pool:
    status=list(pool.map(lambda q:get(folder,q['file'],q['url'],q['sha256'],q['byte_range']),rows))
for x in status: print(*x,sep='\t')
if any(s not in ('verified','restored') for _,s in status):raise SystemExit(2)
