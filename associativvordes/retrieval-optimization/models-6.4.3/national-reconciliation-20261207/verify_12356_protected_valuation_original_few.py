#!/usr/bin/env python3
"""Verify printed Middle French monetary forms without overwriting protected valuation."""
import argparse,gzip,hashlib,json,re,html
from pathlib import Path
from reconcile_national_formation import canon,digest,require
def run(root,stage,out):
 d=root/'valuer-proof-v142'
 page=d/'few14-132.png'
 require(digest(page)=='7c3c6572528b536f1afcac083e6e178679176c94f54dc961539609943067d489','primary FEW scan drift')
 text=(d/'few14-132.txt').read_text()
 require('Mfr. valuation' in text and '1467-1493' in text and 'Fr. value f.' in text and 'Hornk 1599' in text,'printed FEW page does not match the reviewed entries')
 f=d/'tlfi-evaluer.html'
 t=html.unescape(re.sub('<[^>]+>',' ',f.read_text().replace('\\u003c','<').replace('\\u003e','>')))
 require('Dér. avec préf.' in t and re.search(r'1366\s+esvaluer',t),'CNRS printed entry markers changed')
 a=d/'and-value.html'
 require(b'1190-1210'in a.read_bytes() and b'value (in money, etc.)'in a.read_bytes(),'Anglo-Norman monetary noun print evidence mismatched')
 lanes={}
 for ln in ('less','cond'):
  p=root/f'active-handoff-v{stage}'/ln;m=json.loads((p/f'{ln}-receipt.json').read_text());q=p/f'{ln}-residual-scope-coverage.jsonl.gz'
  require(digest(q)=={h['file']:h['sha256']for h in m['outputs']}[q.name],'protected lookup preimage changed')
  b,r=next((b,x['payload']) for b in gzip.open(q,'rb')if (x:=json.loads(b))['id']=='et11:membership:12356')
  require(r['locked'] and not r['changed_membership'] and not r['changed_frequency'] and
   r['preferred']=='stage643:model:val:en:french-pivot:value-nominalization' and len(r['models'])==2,'protected owner hold or archived scope changed')
  lanes[ln]=dict(pinned_sqlite_sha256=m['database_sha256'],exact_archival_scope_sha256=hashlib.sha256(b).hexdigest(),
   previous_hypotheses_preserved=r['models'],previous_preference_preserved=r['preferred'])
 out.write_text(canon(dict(stage=stage,scope='et11:membership:12356',updated_interpretation_not_live_model_commitment=True,lanes=lanes,
  sources=[dict(link='https://lecteur-few.atilf.fr/lire/140/132',original_scan_sha256=digest(page),printed_locus='FEW XIV p.132b, valēre',observation='Separate Middle French valuation head cites 1467–1493; earlier noun value and independently recorded uses of verb valuer are juxtaposed. Same etymon section does not explicitly settle immediate derivational direction.'),
   dict(link='https://www.cnrtl.fr/etymologie/evaluer',response_sha256=digest(f),observation='Explicit noun value as source for évaluer; this cannot automatically be transferred to unprefixed valuer.'),
   dict(link='https://www.anglo-norman.net/entry/value',response_sha256=digest(a),observation='Old Anglo-Norman monetary noun attested 1190–1210, not proof unprefixed continental valuer follows that noun.')],
  still_needed='First Middle French valuation or unprefixed valuer original contextual derivational evidence and decisive native English import source. A documented earlier French noun makes direct borrowing possible and does not disprove independent English formation or establish a distinct first formative.',
  no_historical_preference_frequency_membership_or_rank_changes=True))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True)
 z=p.parse_args();run(z.root,z.version,z.out)
