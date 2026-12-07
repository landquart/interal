#!/usr/bin/env python3
"""Replay the source-verified Hermit lexical interval without a new point estimate."""
import argparse,json,sys
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p/'ru-component-v120-pinned'))
from audit_ru_component_floor import build
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('lane',choices=('less','cond'));cli.add_argument('--base',type=Path,required=True)
 cli.add_argument('--base-sha',required=True);cli.add_argument('--out',type=Path,required=True)
 z=cli.parse_args();print(json.dumps(build(z.base,z.base_sha,z.lane,z.out),ensure_ascii=False,sort_keys=True,separators=(',',':')))
