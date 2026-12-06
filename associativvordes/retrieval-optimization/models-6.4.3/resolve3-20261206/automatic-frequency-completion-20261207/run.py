#!/usr/bin/env python3
"""Deterministic replay from the last published 2026-12-06 normalized-frequency snapshot."""
import argparse, json, subprocess, sys
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--approved-lists',type=Path,required=True);p.add_argument('--raw-corpora',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=False);root=Path(__file__).resolve().parent
 def call(name,*args):subprocess.run([sys.executable,str(root/name),*map(str,args)],check=True)
 h=a.out/'head-result';pos=a.out/'raw-pos-final';r=a.out/'recorded-pool';f=a.out/'final-result'
 call('complete_heads.py','--index',a.index,'--dictionary-artifacts',a.dictionary_artifacts,'--out',h)
 call('audit_frequency_completion.py','--index',a.index,'--out',h,'--report',a.out/'audit-external.json')
 call('raw_pos_update.py','--index',h/'index.sqlite','--dictionary-artifacts',a.dictionary_artifacts,'--raw',a.raw_corpora,'--out',pos)
 call('audit_frequency_completion.py','--index',h/'index.sqlite','--out',pos,'--report',a.out/'audit-original-pos.json')
 call('recorded_pool.py','--index',pos/'index.sqlite','--raw',a.approved_lists,'--out',r)
 call('integrate_recorded_pool.py','--index',pos/'index.sqlite','--recorded',r,'--out',f)
 print((f/'receipt.json').read_text())
if __name__=='__main__':main()
