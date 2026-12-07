#!/usr/bin/env python3
"""Carry forward reviewed same-formative scopes when the exact binding remains unchanged."""
import argparse,collections,functools,gzip,hashlib,json,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda a:hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
uri=lambda a:a.resolve().as_uri()+'?mode=ro&immutable=1'
PIN='0ce5976b441d31fc34d1f4202ca3825912c3d20f1b06056e343f04db5b7c04fd'
DE={'less':'0a06752ab74df070e6e9ebd9a218ac0948cc8ad4e42f3f38a072844cb7478f36','cond':'22c7268d6fe5c7705ce967bfca906d68679802e72f1328afbae989ef95065302'}
def packed(path):
 with gzip.open(path,'rb')as f:
  for b in f: yield json.loads(b)
def run(root,dbp,out,lane):
 en=root/'en-v137-postroot/v137-postroot-signed.json'
 de=root/f'de-v137-postroot/{lane}-retains-holds.jsonl'
 require(digest(en)==PIN and digest(de)==DE[lane],'source dispositions changed')
 old=root/f'v136-proof/{lane}-unchanged-serial-scope-register.jsonl.gz'
 prior=json.loads((old.parent/f'{lane}-unchanged-serial-scope-receipt.json').read_text())
 require(prior['canonical_scope_receipt_sha256']==digest(old),'old exact register drift')
 w=root/'v137-proof'/f'{lane}-postroot-lineage-census.json'
 current=json.loads(w.read_text())
 d=sqlite3.connect(uri(dbp),uri=True)
 @functools.lru_cache(None)
 def binding(s):
  z=d.execute('select m.id,m.sense_id,m.lexeme_id,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(s,)).fetchall()
  return z[0]if len(z)==1 else None
 @functools.lru_cache(None)
 def native(lang):
  return sqlite3.connect(uri(root/f'v107-original-cache/{lang}-original-lexical-cache.sqlite'),uri=True)
 def raw(lang,word,line,hs):
  t,=native(lang).execute('select sha256,body_z from raw where line=? and word=?',(line,word)).fetchall()
  b=zlib.decompress(t[1]);require(t[0]==hs==sha(b),'physical derivation receipt differs')
  return json.loads(b)
 def match(sc,si,le,mo,hs=None):
  a=binding(sc)
  return a is not None and a[1:4]==(si,le,mo) and (hs is None or sha(a[-1])==hs)
 changed=[]; clean={}
 def keep(a):
  if a['scope'] in clean:
   b=clean[a['scope']]
   require(b['exact_sense']==a['exact_sense'] and b['live_scope_payload_sha256']==a['live_scope_payload_sha256'],'contradictory duplicate proof')
   b.setdefault('additional_serial_proof_sha256',[]).append(a['original_serial_role_sha256'])
  else:clean[a['scope']]=a
 for r in packed(old):
  a=binding(r['exact_parent_scope'])
  if a and a[1]==r['exact_parent_sense'] and a[3]==r['active_model'] and sha(a[-1])==r['live_parent_payload_sha256'] and match(
      r['scope'],r['exact_sense'],r['lexeme'],r['active_model'],r['live_scope_payload_sha256']):keep(r)
  else:changed.append(r['scope'])
 def row(lang,r,model,h,anchor=None):
  a=binding(r['scope'])
  require(match(r['scope'],r['sense'],r['lexeme'],model,r.get('active_membership_sha256')),'exact kept scope changed')
  b=binding(anchor)if anchor else a
  require(b is not None and b[3]==model,'exact serial parent left shared model')
  keep(dict(lane=lane,language=lang,scope=a[0],exact_sense=a[1],lexeme=a[2],word=r['word'],active_model=model,
     live_scope_payload_sha256=sha(a[-1]),exact_parent_scope=b[0],exact_parent_sense=b[1],live_parent_payload_sha256=sha(b[-1]),
     original_serial_role_sha256=h,does_not_close_competitor_coverage=True,skip_duplicate_unchanged_morphology_only=True,
     reviewed_as_shared_active_descendants_without_standalone_parent=not anchor))
 ens=[r for r in json.loads(en.read_text())['proof_and_new_route_rows'] if r['lane']==lane and r['result'].startswith('retain_')]
 for r in ens:
  p=r['source_original'];a=raw('en',r['word'],p['line'],p['sha256'])
  require(set(p['slot_ids'])<={x.get('id') for x in a['senses']if not x.get('form_of') and not x.get('alt_of')},'reviewed EN reading not exact')
  p=r['proven_serial_parent']
  if p:
   a=raw('en',p['word'],p['source_line'],p['source_sha256'])
   require(any(j.get('id')==p['slot_id'] and not j.get('form_of') and not j.get('alt_of') for j in a['senses']),'EN parent source absent')
   require(binding(p['scope'])[1]==p['sense'],'serial parent sense moved')
  else:
   p0=r['coextensive_current_model_receipt'];a=raw('en','constant',p0['source_line'],p0['exact_constant_adjective_source_sha256'])
   require(any(j.get('id')==p0['source_slot_id'] for j in a['senses']),'coextensive adjective parent absent')
   ids=[x[0]for x in d.execute('select m.lexeme_id from binding b join membership m on m.id=b.membership_id where b.model_id=? order by m.lexeme_id',(r['old_model'],))]
   require(ids==p0['member_lexemes'],'coextensive member roster changed')
  row('en',r,r['old_model'],sha(canon(r)),p['scope']if p else None)
 for b in de.read_bytes().splitlines():
  r=json.loads(b)
  if r['status'] not in {'shared_first_lexical_noun_no_split','shared_early_adjectival_branch_no_split'}:continue
  p=r['raw_original_entry'];a=raw('de',p['word'],p['line'],p['raw_sha256'])
  require(a['pos']==p['pos'] and bool(p['senses']),'reviewed DE reading not exact')
  for s in r['original_sources'].values():require(digest(de.parent/s['file'])==s['raw_sha256'],'German documentary bytes changed')
  row('de',r,r['current_model'],sha(b))
 require(digest(dbp)==current['sqlite_sha256'],'current exact DB preimage differs')
 out.mkdir(exist_ok=True,parents=True);p=out/f'{lane}-unchanged-serial-scope-register.jsonl.gz'
 p.write_bytes(gzip.compress(''.join(canon(x)+'\n'for _,x in sorted(clean.items())).encode(),mtime=0))
 receipt=dict(lane=lane,sqlite_sha256=current['sqlite_sha256'],verified_active_serial_scope_counts=dict(collections.Counter(x['language']for x in clean.values())),
   changed_context_review_needed=changed,canonical_scope_receipt_sha256=digest(p),rank_or_inventory_not_inferred=True)
 (out/f'{lane}-unchanged-serial-scope-receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();run(a.root,a.index,a.out,a.lane)
