"""Offline, private development diagnostics. Input must already exclude reserved holdout."""
import argparse, sys, json, os, hashlib
import stanza, torch
from stanza.models.common.doc import Document
p=argparse.ArgumentParser()
p.add_argument('input',help='Pre-separated, dev-only UTF-8 JSONL: {id,text}; no final-frame data')
p.add_argument('--models',required=True)
p.add_argument('--config',choices=['fast','char'],default='fast')
p.add_argument('--threads',type=int,default=1)
a=p.parse_args()
torch.set_num_threads(a.threads)
torch.set_num_interop_threads(1)
pos='combined_'+('nocharlm' if a.config=='fast' else 'charlm')
nlp=stanza.Pipeline('fr',dir=a.models,package=None,processors={'tokenize':'combined_nocharlm','mwt':'combined','pos':pos,'lemma':'combined_nocharlm'},download_method=None,use_gpu=False,verbose=False)
def run(rows):
 results=nlp.bulk_process([Document([],text=r['text']) for r in rows])
 for r,d in zip(rows,results,strict=True):
  assert d.text==r['text']
  ts=[]
  for s in d.sentences:
   for t in s.tokens:
    lo,hi=t.start_char,t.end_char
    if not (0<=lo<hi<=len(d.text)): raise ValueError(f'bad span: {r["id"]}')
    for j,w in enumerate(t.words):
     ts.append([lo,hi,j,d.text[lo:hi],w.text,w.lemma,w.upos,w.feats])
  print(json.dumps({'id':r['id'],'text_sha256':hashlib.sha256(d.text.encode()).hexdigest(),'tokens':ts},ensure_ascii=False))
with open(a.input,encoding='utf-8') as f:
 rows=[]
 for l in f:
  r=json.loads(l)
  if r.get('split')!='dev': raise ValueError('only explicitly marked dev rows accepted')
  rows.append(r)
  if len(rows)>=12: run(rows); rows=[]
 if rows: run(rows)
