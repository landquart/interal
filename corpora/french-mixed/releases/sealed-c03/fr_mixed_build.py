#!/usr/bin/env python3
"""Replay the released French corpus from its checksum-pinned private parent C03.
Example: python fr_mixed_build.py /authorized/fr_mixed_working_checkpoint.jsonl.zst /output
This independently rebuilds the sealed deliverable, not an unverified acquisition of live web pages.
See the upstream acquisition/screening/dedup scripts in corpora/french-mixed/pipeline.
"""
import argparse,hashlib,sys,json
from pathlib import Path
import zstandard
sys.path.insert(0,str(Path(__file__).absolute().parent/'pipeline'))
from fr_freeze_c03 import main as freeze
from fr_verify_corpus import audit
FINAL='a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4'
def entry():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('parent');a.add_argument('out');x=a.parse_args()
 out=Path(x.out);target=out/'fr_mixed_46124167.jsonl.zst'
 if target.exists():
  with target.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
  if actual!=FINAL:raise SystemExit('Existing output differs; use a new directory.')
 else:freeze(x.parent,out)
 audit(target,out/'audit')
 tab=json.loads((out/'audit'/'independent-surface-recheck.json').read_text())
 assert tab['input_sha256']==FINAL and tab['rows']==233463 and tab['independently_recounted_words']==46124167 and not tab['checks']
 print(json.dumps({'sealed_sha256':FINAL,'records':tab['rows'],'words':tab['independently_recounted_words'],'byte_identity_verified':True}))
if __name__=='__main__':entry()
