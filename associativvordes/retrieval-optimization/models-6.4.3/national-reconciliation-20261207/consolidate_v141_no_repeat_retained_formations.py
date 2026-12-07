#!/usr/bin/env python3
"""Pin unchanged exact reviewed formative routes, without excluding any future ranking work."""
import argparse,collections,functools,gzip,hashlib,json,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
EN=(('140','668d716435ff1fb6773decfe796f8aadeb8b3fee3e52099546b64dbdefa592c3'),('141','ab3eeae22666fdc40cedd998db08cc1f45a793052387a5fac768ea8ba719fced'))
DE={
'less':(('140','direkt-retained','2da55c377a38cce090b04394abe818d39aba4f8ace2e42b6c7d4b87dd34257ca'),('141','ced-exact-retained','46fe5d726891432132a2bb050a29f867324afb03cd54526f3f0c47e5c1c35d1e')),
'cond':(('140','direkt-retained','a0c88060df4772c2ced98156b39ec6493ce6c59639f3429bbcd694f2240e991a'),('141','ced-exact-retained','e6e8872f119818ef7a34e83ad8dd5c8fc8a14a4aad408cd7184876301ce78792'))}
def read(p,pin):
 require(digest(p)==pin,'reviewed source record changed')
 return [(json.loads(b),sha(b.rstrip(b'\r\n'))) for b in p.open('rb')]
def run(n,stage,out):
 for l in ('less','cond'):
  p=n/f'active-handoff-v{stage}'/l
  meta=json.loads((p/f'{l}-receipt.json').read_text())
  f=p/f'{l}-approved-lexeme-frequency-intervals.jsonl.gz'
  require(digest(f)=={q['file']:q['sha256']for q in meta['outputs']}[f.name],'incoming exact binding export drift')
  exact={}
  for b in gzip.open(f,'rb'):
   u=json.loads(b)
   for x in u['live_scopes']:
    require(x['scope']not in exact,'duplicate live scope')
    exact[x['scope']]=dict(sense=x['sense'],model=x['model'],lexeme=u['lexeme'],word=u['word'],language=u['language'])
  rows={}
  stale=[]
  def add(key,si,m,li,h,anchor=None):
   a=exact.get(key)
   if not a or (a['sense'],a['model'],a['lexeme'])!=(si,m,li) or anchor and (
       anchor[0]not in exact or exact[anchor[0]]['sense']!=anchor[1]or exact[anchor[0]]['model']!=m):
    stale.append(key);return
   if key not in rows:
    rows[key]=dict(a,scope=key,lane=l,reviewed_serial_formative_proofs=[],skip_exact_morphology_only=True,rank_competition_and_source_availability_stay_open=True,
      nonunique_lexical_readings_not_unified=True)
   rows[key]['reviewed_serial_formative_proofs'].append(h)
  base=n/'v137-proof'/f'{l}-unchanged-serial-scope-register.jsonl.gz'
  br=json.loads((base.parent/f'{l}-unchanged-serial-scope-receipt.json').read_text())
  require(digest(base)==br['canonical_scope_receipt_sha256'],'prior exact serial ledger changed')
  for r in map(json.loads,gzip.open(base,'rb')):
   add(r['scope'],r['exact_sense'],r['active_model'],r['lexeme'],r['original_serial_role_sha256'],(r['exact_parent_scope'],r['exact_parent_sense']))
  for k,fn,pin in DE[l]:
   for r,h in read(n/f'de-v{k}-postroot/{l}-{fn}.jsonl',pin):
    require(r['status'].startswith('retained_') or 'no_split' in r['status'],'scope is not an explicit retained category')
    require(r['not_membership_or_frequency_change'] and 'raw_original_entry'in r,'missing negative control scope witness')
    add(r['scope'],r['sense'],r['current_model'],r['lexeme'],h)
  for k,pin in EN:
   for r,h in read(n/f'en-v{k}-postroot/v{k}-postroot-exact.jsonl',pin):
    if r['lane']!=l or not r['result'].startswith('retain_'):continue
    require(r['source_original']['slot_ids'] and r['membership_frequency_immutable'] and r['proposed_model'] is None,'unproven retained source')
    a=r.get('proven_serial_parent')
    add(r['scope'],r['sense'],r['old_model'],r['lexeme'],h,(a['scope'],a['sense'])if a else None)
  dst=out/f'{l}-serial-no-repeat-current-model-only.jsonl.gz'
  dst.write_bytes(gzip.compress(''.join(canon(dict(x,reviewed_serial_formative_proofs=sorted(set(x['reviewed_serial_formative_proofs']))))+'\n'for _,x in sorted(rows.items())).encode(),mtime=0))
  res=dict(stage=stage,lane=l,verified_db_sha256=meta['database_sha256'],
    unchanged_exact_scope_counts=dict(collections.Counter(x['language']for x in rows.values())),
    stale_scopes_require_exact_new_review=sorted(set(stale)),export_sha256=digest(dst),morphology_lookup_only_not_exclusion=True)
  (out/f'{l}-serial-no-repeat-current-model-only-receipt.json').write_text(canon(res)+'\n')
  print(canon(res))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run(a.root,a.version,a.out)
