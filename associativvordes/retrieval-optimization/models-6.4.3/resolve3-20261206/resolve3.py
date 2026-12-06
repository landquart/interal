#!/usr/bin/env python3
"""Exact-scope research disposition. The previous owner index is not overwritten."""
import argparse,gzip,hashlib,json
from pathlib import Path
PIN='82c164f1a02f3c69e2b9053d73f2f81714bda2f8128e7351b5f1c307c1a42c88'
DECISIONS={
 'et11:membership:10843': {'word':'solvant','status':'working_model_selected','model':'counterfactual:fr:solu:learned-deverbal-noun:-ant','first_component':'-ant','reason':'Académie explicitly identifies learned solvere derivation on the analogy of dissolvant; Larousse independently lists solvere as etymon (not proof of independence of its sources). Prefer direct learned formation for research. TLFi and dependent Usito retain the dissolvant reformation route.','sources':['https://www.dictionnaire-academie.fr/article/A9S2045','https://www.larousse.fr/dictionnaires/francais/solvant/73366','https://www.cnrtl.fr/etymologie/solvant']},
 's642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935':{'word':'cedural','status':'no_demonstrated_model_retained_candidate','model':None,'first_component':None,'reason':'The only located head entry asserts cedere + -al with no independent use citation and no account of -ur-. No admissible demonstrated first formative. Do not invent a -ur- intermediate or remove the protected membership; keep the candidate and allow reopening if evidence is found.','sources':['https://en.wiktionary.org/wiki/cedural']},
 'stage64:confirmed-membership:402d3cae291156a6558508bd3bf33233abc5ef51fb7932854d6680c605a77156':{'word':'héritage','status':'working_model_selected_protected_conflict_retained','model':'stage643:model:hered:fr:latin-pivot:hereditas','first_component':'-itas','reason':'Prefer the documented ThLL VI.3 col. 2643 lines 52–55 classification of heredito under hereditas. Under this analysis both immediate French routes converge on hereditas; retain direct verbal alternative and frozen commissioned conflict.','sources':['https://www.dictionnaire-academie.fr/article/A9H0542','https://www.cnrtl.fr/etymologie/h%C3%A9ritage','https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3ALat.ls.perseus-eng2-n20522/','closeout-replay-20261206/heritage-thll-verbal-route.md']}}
def run(src,out):
 raw=src.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
 rows=[json.loads(s) for s in gzip.decompress(raw).splitlines()];assert len(rows)==3 and {r['scope'] for r in rows}==set(DECISIONS)
 ledger=[]
 for r in rows:
  d=DECISIONS[r['scope']];assert r['word']==d['word'];ledger.append({'scope':r['scope'],'lexeme':r['lexeme'],'sense':r['sense'],'family':r['family'],'language':r['language'],'previous':r,'decision':d,'exclusive_historical_proof':False,'owner_membership_changed':False,'IPM_changed':False})
 out.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
 return ledger
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.src,a.out)
