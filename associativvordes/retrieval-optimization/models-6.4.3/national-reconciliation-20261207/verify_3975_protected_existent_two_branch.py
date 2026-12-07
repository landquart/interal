#!/usr/bin/env python3
"""Verify author source evidence of two donor routes without reopening protected scope #3975."""
import argparse,gzip,hashlib,itertools,json,re
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
M={'counterfactual:en:exist:latin-pivot:exsistens','counterfactual:en:exist:latin-pivot:exsistentia'}
def run(root,latin,out):
 d=root/'en-exist-protected-v140'; a=(d/'ox-existent.html').read_bytes(); t=(d/'tlfi-existence.html').read_bytes()
 require(b'exsistent-' in a and b'coming into being' in a and b'Word Origin' in a,'Oxford etymology not visible')
 require(b'Emprunt\xc3\xa9 du bas latin existentia' in t,'French Academy origin not visible')
 b=next(itertools.islice(latin.open('rb'),17619,17620))
 ss=b.split(b'</entryFree>',1)[0]+b'</entryFree>'
 require(digest(latin)=='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32' and
   b'id="n17222"' in ss and b'<hi rend="ital">to exist</hi>'in ss and b'ex-sisto' in ss,'classical verb locus lost')
 sources=[
  dict(url='https://www.oxfordlearnersdictionaries.com/us/definition/english/existent_1',sha256=sha(a),claim='Publisher derives English adjective directly from Latin exsistent-, but does not establish a separately lexicalized ancient adjective before the noun.'),
  dict(url='https://www.cnrtl.fr/etymologie/existence',sha256=sha(t),claim='Academy published etymology documents French existence from independently lexicalized late Latin noun existentia; does not itself settle the English back-formation alternative.'),
  dict(url='https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.04.0059:entry=exsisto',physical_line=17620,entry='n17222',sha256=sha(ss),claim='Lewis–Short independently documents classical verb and both manifestation and being. No distinct exsistens adjective is labeled in this entry. Lack of a label is not corpus proof of absence.')
 ]
 out0={}
 for l in ('less','cond'):
  p=root/f'active-handoff-v139/{l}'
  m=json.loads((p/f'{l}-receipt.json').read_text())
  f=p/f'{l}-residual-scope-coverage.jsonl.gz'
  require(digest(f)=={z['file']:z['sha256']for z in m['outputs']}[f.name],'protected export drift')
  raw,x=next((raw,json.loads(raw)['payload'])for raw in gzip.open(f,'rb')if json.loads(raw)['id']=='et11:membership:3975')
  require(set(x['models'])==M and x['preferred']=='counterfactual:en:exist:latin-pivot:exsistens' and x['locked'] and not x['changed_membership'] and not x['changed_frequency'],'retained protected branches changed')
  f=p/f'{l}-model-census.jsonl.gz'
  require(digest(f)=={z['file']:z['sha256']for z in m['outputs']}[f.name],'candidate census drift')
  d0={z['model']for z in map(json.loads,gzip.open(f,'rb'))};require(not d0&M,'counterfactual model presently live')
  out0[l]=dict(pinned_sqlite_sha256=m['database_sha256'],exact_protected_row_hash=sha(raw),preferred_still_protected=x['preferred'],
    unchanged_historical_F=x['evidence']['direct_model_review']['record']['F'],retained_distinct_hypotheses=x['models'],effect_on_current_model_inventory='none; neither counterfactual is active')
 out.write_text(canon(dict(scope='et11:membership:3975',sources=sources,lanes=out0,
   why_not_merging='Both routes contain the inflected stem, but the noun route may have lexicalized -ia directly on a verbal participle; source evidence here does not establish independent first adjective lexicalization in that route.',
   evidence_only_and_no_reopening=True))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','latin','out'):p.add_argument('--'+k,type=Path,required=True)
 z=p.parse_args();run(z.root,z.latin,z.out)
