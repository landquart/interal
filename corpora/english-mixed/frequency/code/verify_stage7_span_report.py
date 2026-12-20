#!/usr/bin/env python3
"""Validate unique Stage 7 span-miss counts without resampling or changing any labels."""
import argparse,collections,json
from pathlib import Path
import stage1_build as base

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mechanical_and_blind',type=Path);p.add_argument('--repair-legacy-report-only',action='store_true');q=p.parse_args();d=json.loads(q.mechanical_and_blind.read_bytes());g=d['linguistic_holdout'];old=g['unmatched_by_genre'];scores=g['scores'];want={}
 for genre in base.TARGET:
    scored=scores['corrected:'+genre]['exact_span'];n=scored['total']-scored['agree']
    if n:want[genre]=n
 assert sum(want.values())==scores['corrected:corpus']['exact_span']['total']-scores['corrected:corpus']['exact_span']['agree']
 if want!=old:
    if not q.repair_legacy_report_only or old!={k:2*n for k,n in want.items()}:raise ValueError('Unexpected validation report span counter mismatch')
    g['unmatched_by_genre']=want;base.put_json(q.mechanical_and_blind,d)
 print(json.dumps({'unique_missing_model_spans':sum(want.values()),'unique_missing_model_spans_by_genre':want,'math_and_all_blind_scores_unchanged':True}))
