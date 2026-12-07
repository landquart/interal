#!/usr/bin/env python3
"""Separate complete SQL diff check over the exact locale-preserving source change."""
import argparse,contextlib,json,sys
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p/'ru-component-v120-pinned'))
from audit_ru_component_floor import audit,rd
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('old',type=Path);q.add_argument('new',type=Path);q.add_argument('lane');a=q.parse_args()
 with contextlib.closing(rd(a.old)) as l,contextlib.closing(rd(a.new))as r:o=audit(l,r)
 print(json.dumps(dict(o,lane=a.lane),ensure_ascii=False,sort_keys=True,separators=(',',':')))
