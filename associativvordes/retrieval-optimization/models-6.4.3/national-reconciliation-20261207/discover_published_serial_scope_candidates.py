#!/usr/bin/env python3
"""Find cross-model s642 continuations via exact admitted parent and original physical slot."""
import argparse,collections,gzip,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
PR={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','de':'e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520','ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}
def run(db,archives,lane,out):
 p=db.resolve(); c=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
 query="""with b as (
  select a.id,a.sense_id,a.lexeme_id,a.family,a.language,a.payload,x.model_id
  from membership a join binding x on x.membership_id=a.id where a.language in ('en','de','ru'))
 select a.id,a.sense_id,a.lexeme_id,a.family,a.language,a.payload,a.model_id,b.id,b.sense_id,b.lexeme_id,b.payload,b.model_id
 from b a join b b on b.id=json_extract(a.payload,'$.source.published_binding.parent_membership_id')
 where a.id like 's642:membership:%' and a.model_id!=b.model_id and a.family=b.family and a.language=b.language
 order by a.language,a.id
 """
 def deny(t,s):
  return bool(c.execute(f'select 1 from {t} where scope=?',(s,)).fetchall())
 locs=collections.defaultdict(dict); todo=[]; counts=collections.Counter()
 for s,si,le,fa,lg,z,m,t,ti,tle,w,n in c.execute(query):
  a,b=map(json.loads,(z,w));src=a['source']['published_binding'];loc=src.get('source_locus')
  exact=dict(lane=lane,language=lg,scope=s,sense=si,lexeme=le,family=fa,active_model=m,exact_admitted_parent_scope=t,
   parent_sense=ti,parent_model=n,parent_lexeme=tle,active_scope_payload_sha256=sha(z),parent_scope_payload_sha256=sha(w),
   word=src.get('word'),parent_word=src['parent_word'],source_locus=loc,exact_intake=src,parent_gloss=b.get('gloss'),
   current_gloss=a.get('gloss'),prohibited_owner_or_suspended_transfer=deny('suspended_experimental_binding',s),
   previous_owner_exact_route=deny('stage643_owner_postroot_batch_scope_route_history',s),
   does_not_document_equivalence_without_reading_and_historical_verification=True)
  todo.append(exact)
  if not loc or len(loc)!=5 or loc[:2]!=[lg,PR[lg]]:
   exact['status']='not_pinned_to_recovered_source_edition';continue
  if loc[2] not in locs[lg]:locs[lg][loc[2]]=[]
  locs[lg][loc[2]].append(exact)
 for l,q in locs.items():
  f=archives/f'{l}.gz'
  if not f.exists() or digest(f)!=PR[l]:
   for w in q.values():
    for x in w:x['status']='matching_original_archive_not_available'
   continue
  seen=set()
  with gzip.open(f,'rb')as a:
   for i,rb in enumerate(a,1):
    if i not in q:continue
    seen.add(i);y=json.loads(rb);h=sha(rb);h_strip=sha(rb.rstrip(b'\r\n'))
    for x in q[i]:
     lg,ed,j,hs,slot=x['source_locus']
     require(y.get('lang_code')==l and hs in (h,h_strip)and slot<len(y.get('senses',[])), 'archived source row or sense slot differs')
     sense=y['senses'][slot];s=y['word'];au=x['exact_intake'];p0=au.get('source_reading',{})
     require(au['id']==x['scope'] and au['sense_id']==x['sense'] and au['lexeme_id']==x['lexeme'] and p0.get('exact_source_slot')==slot,'exact active intake identity changed')
     x['word']=s
     templates=[t for t in y.get('etymology_templates',[]) if t['name']in ('compound','affix','prefix','suffix')and
       any(str(v).casefold()==x['parent_word'].casefold() for k,v in t['args'].items() if k!='1')]
     x.update(exact_recovered_older_source=dict(sha256_including_newline=h,recorded_hash_includes_newline=hs==h,pos=y['pos'],
                 raw_reading_id=sense.get('id'),readings=sense.get('glosses',[]),role_tags=sense.get('tags',[]),
                 schematic_form_only=bool(sense.get('form_of') or sense.get('alt_of')),root_relative_candidate_templates=templates),
              status='verified_exact_old_slot_check_recipient_semantics_and_first_formative')
    if len(seen)==len(q):break
   require(len(seen)==len(q),'indexed physical positions not found')
 for x in todo:counts[x['language'],x['status']]+=1
 out.mkdir(parents=True,exist_ok=True); dst=out/f'{lane}-cross-model-alias-parent-lookup.jsonl.gz'
 dst.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in todo).encode(),mtime=0))
 receipt=dict(lane=lane,db_sha256=digest(db),counts=[list(k)+[v]for k,v in sorted(counts.items())],
    morphology_question_hints_only_no_canonical_mutations=True,export_sha256=digest(dst))
 (out/f'{lane}-cross-model-alias-parent-lookup-receipt.json').write_text(canon(receipt)+'\n')
 print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','archives','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 a=p.parse_args();run(a.index,a.archives,a.lane,a.out)
