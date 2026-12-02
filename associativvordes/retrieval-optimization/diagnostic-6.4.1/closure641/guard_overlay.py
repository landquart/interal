"""Expose guarded spelling hypotheses without mutating authority or sense decisions."""
import gzip,hashlib,json
from zipfile import ZipFile
PIN='08922d4fa6285844091661eb574fe2dceb0445c113fd388e08cf5c1fd200fa5c'
def load_guard(path):
 with ZipFile(path) as z:
  raw=z.read('guard1/root_bound_free_typed.jsonl.gz');r=json.loads(z.read('guard1/receipt.json'))
 if hashlib.sha256(raw).hexdigest()!=PIN or r['output_pins']['root_bound_free_typed.jsonl.gz']!=PIN or r['new_memberships']!=0 or r['production_changed']:raise ValueError('Guard integrity failure')
 out={}
 for x in map(json.loads,gzip.decompress(raw).splitlines()):
  k=(x['query'],x['language'],x['word'])
  if k in out or x['status']!='candidate_only' or not x['witnesses']:raise ValueError('Guard row invalid')
  out[k]=x
 if len(out)!=r['variants']['root_bound_free_typed']['new_pairs']:raise ValueError('Guard count failure')
 return out
def attach_guard(result,overlay,query,language,word):
 if overlay is None:return result
 return {**result,'root_guarded_spelling_candidate':overlay.get((query,language,word))}
