"""Read immutable Stage 6.4.1 supplementary spelling candidates, never authority."""
import hashlib,json
from pathlib import Path
from zipfile import ZipFile
ROUTES_SHA256='0534f6be461d391e71a835988edd5e747f1127db54fdf5e800d8bfb63f0c5fda'

def load_overlay(path):
 with ZipFile(Path(path)) as z:
  receipt=json.loads(z.read('consolidated/receipt.json'));raw=z.read('consolidated/candidate-routes.jsonl')
 if hashlib.sha256(raw).hexdigest()!=ROUTES_SHA256 or receipt['output_pins']['candidate-routes.jsonl']!=ROUTES_SHA256 or receipt['new_memberships']!=0 or receipt['production_changed']:
  raise ValueError('Supplementary route integrity failure')
 result={}
 for r in map(json.loads,raw.splitlines()):
  k=(r['query'],r['language'],r['word'])
  if k in result or not k[0] or k[1] not in ('de','en','es','fr','it','ru') or not k[2] or r['status']!='candidate_only' or r['tier'] not in ('primary','extended_review') or not r['witnesses'] or any(not w.get('mode') or not w.get('witness') for w in r['witnesses']):raise ValueError('Invalid candidate row')
  result[k]=r
 if len(result)!=receipt['extended_union_pairs'] or sum(r['tier']=='primary' for r in result.values())!=receipt['primary_pairs']:raise ValueError('Supplementary census failure')
 return result

def attach_overlay(result,overlay,query,language,word):
 if overlay is None:return result
 return {**result,'supplementary_spelling_candidate':overlay.get((query,language,word))}
