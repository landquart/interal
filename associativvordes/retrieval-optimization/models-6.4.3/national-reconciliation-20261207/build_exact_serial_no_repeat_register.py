#!/usr/bin/env python3
"""Carry forward proven unchanged serial branch scopes; never closes rank/search coverage."""
import argparse,collections,functools,gzip,hashlib,json,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
EN='c7cbe1a55255e40e7364c1093ae1449272500e8757e5c30ca5bf9c85bb3ca74a'
DE={'less':'d42907eff40f234a8cd0cf40566bf42eaf10395cfb82a465f70f4cb9a4ae0e0e','cond':'c60237d9e63900d755277829f9184a46e1b719258dcdf19ce6587ad1fb10e1f0'}
sha=lambda a:hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
uri=lambda a:a.resolve().as_uri()+'?mode=ro&immutable=1'
def run(root,dbp,out,lane):
 en=root/'en-v136-postroot/v136-postroot-exact.jsonl'
 de=root/f'de-v135-postroot/{lane}-retained-serial.jsonl'
 require(digest(en)==EN and digest(de)==DE[lane],'serial journal changed')
 e0=root/'v107-original-cache/en-original-lexical-cache.sqlite'
 require(digest(e0)=='bc3e7c565e210795ccb7c95da894dc71bf4de352c5e263f178f233157ef8aec5','English raw original edition changed')
 d=sqlite3.connect(uri(dbp),uri=True);rd=sqlite3.connect(uri(e0),uri=True)
 @functools.lru_cache(None)
 def binding(s):
  z=d.execute('select m.id,m.sense_id,m.lexeme_id,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(s,)).fetchall()
  return z[0]if len(z)==1 else None
 def literal(w,line,h,selected):
  z,=rd.execute('select sha256,body_z from raw where line=? and word=?',(line,w)).fetchall()
  b=zlib.decompress(z[1]);require(z[0]==h==sha(b),'physical derivation receipt differs')
  a=json.loads(b);require(all(x in {q.get('id')for q in a['senses']if not q.get('form_of') and not q.get('alt_of')}for x in selected),'exact source sense absent')
 def file(p):
  for b in p.read_bytes().splitlines():
   r=json.loads(b);yield r,sha(b)
 q=gzip.open(root/f'active-handoff-v135/{lane}/{lane}-approved-lexeme-frequency-intervals.jsonl.gz','rb')
 with q as src:
  old={sha(x):json.loads(x)for x in src}
 clean=[];changed=[]
 def mark(k,r,h,word,scope,parent,old_model):
  clean.append(dict(lane=lane,language=k,scope=scope[0],exact_sense=scope[1],lexeme=scope[2],word=word,active_model=old_model,
       live_scope_payload_sha256=sha(scope[-1]),exact_parent_scope=parent[0],exact_parent_sense=parent[1],live_parent_payload_sha256=sha(parent[-1]),
       original_serial_role_sha256=h,does_not_close_competitor_coverage=True,skip_duplicate_unchanged_morphology_only=True))
 for r,h in file(en):
  if r['lane']!=lane or r['result']!='retain_exact_serial_current_model':continue
  p=r['proven_serial_parent'];sc=binding(r['scope']);ps=binding(p['scope'])
  if sc is None or ps is None or sc[1:4]!=(r['sense'],r['lexeme'],r['old_model'])or ps[1]!=p['sense']or ps[3]!=p['model'] or p['model']!=r['old_model']:
   changed.append(r['scope']);continue
  a=old[r['exact_binding_export_sha256']];b=old[p['exact_frequency_export_sha256']]
  require(a['word']==r['word'] and b['word']==p['word'] and dict(scope=ps[0],sense=ps[1],model=ps[3])in b['live_scopes'],'prior exact known parent differs')
  t=r['source_original'];literal(r['word'],t['line'],t['sha256'],t['slot_ids'])
  literal(p['word'],p['source_line'],p['source_sha256'],[p['slot_id']])
  mark('en',r,h,r['word'],sc,ps,r['old_model'])
 for r,h in file(de):
  require(r['status']=='retained_exact_serial_no_independent_first_formative' and r['not_rank_or_model_migration']and r['not_general_sense_equivalence'],'DE exact verified disposition missing')
  sc=binding(r['scope']);ps=binding(r['anchor_scope'])
  if sc is None or ps is None or sc[1:4]!=(r['sense'],r['lexeme'],r['model'])or ps[1]!=r['anchor_sense']or ps[3]!=r['model'] or sha(sc[-1])!=r['active_sha256']or sha(ps[-1])!=r['anchor_sha256']:
   changed.append(r['scope']);continue
  a=r['historical_article']
  require(digest(root/'de-v135-postroot'/a['file'])==a['raw_sha256'],'German original printed role changed')
  mark('de',r,h,r['word'],sc,ps,r['model'])
 require(len({x['scope']for x in clean})==len(clean),'duplicate reviewed scope')
 out.mkdir(exist_ok=True,parents=True);p=out/f'{lane}-unchanged-serial-scope-register.jsonl.gz'
 p.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in sorted(clean,key=lambda r:r['scope'])).encode(),mtime=0))
 receipt=dict(lane=lane,sqlite_sha256=digest(dbp),verified_active_serial_scope_counts=dict(collections.Counter(x['language']for x in clean)),
   changed_context_review_needed=changed,canonical_scope_receipt_sha256=digest(p),rank_or_inventory_not_inferred=True)
 (out/f'{lane}-unchanged-serial-scope-receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();run(a.root,a.index,a.out,a.lane)
