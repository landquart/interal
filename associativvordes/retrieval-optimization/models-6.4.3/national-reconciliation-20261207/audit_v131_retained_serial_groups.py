#!/usr/bin/env python3
"""Prove reviewed retain-together decisions still match complete current scope rosters."""
import argparse,collections,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
def checks(root,dbp,out,lane):
 sha=lambda b:hashlib.sha256(b if isinstance(b,bytes)else b.encode()).hexdigest()
 rus=root/'ru-pon-formation-correction'
 ger=root/'de-v126-prefix-suffix-more'
 r0=rus/'v123-ru-all71-morphology-triage.jsonl';r1=rus/'v123-ru-prefix-census.jsonl'
 g0=ger/'serial-holds-v129/v129-de-serial-holds-and-retains.jsonl'
 require(digest(r0)=='b10a9e7d660d447352321b36390cd32cac79b44118bf4fb2f21515333dee84f8' and
   digest(r1)=='ed819e04f444bf961a2954e3938782143967968ccce1816fa49aef0e64f970c9' and
   digest(g0)=='de270f82c401b7e42407eeb3ad2cc2aaff0d54f2e2eea8e89adeb601d02fc729','reviewed original serial decision artifact drift')
 rr={x['model']:x for x in map(json.loads,r1.read_text().splitlines())if x['lane']==lane}
 c=sqlite3.connect(dbp.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def live(m):
  return {s:dict(sense=si,lexeme=x,word=w,membership_payload_sha256=sha(z))for s,si,x,w,z in c.execute('''
   select m.id,m.sense_id,m.lexeme_id,l.word,m.payload from binding b join membership m on b.membership_id=m.id
   join ipm_lexeme l on l.id=m.lexeme_id where b.model_id=? order by m.id
  ''',(m,))}
 out.mkdir(exist_ok=True,parents=True); good=[]; changed=[]
 for b in r0.read_bytes().splitlines():
  a=json.loads(b)
  if a['status']!='serial_supported_no_split':continue
  old=rr[a['model']]
  oldmap={j['membership']:dict(sense=j['sense'],lexeme=j['lexeme'],word=j['word'],membership_payload_sha256=j['membership_hash'])for j in old['bindings']}
  curr=live(a['model'])
  if oldmap!=curr or set(a['identifiers'])!=set(curr):
   changed.append(dict(model=a['model'],source_role_sha256=sha(b),status='prior_serial_review_requires_new_scope_audit'))
   continue
  good.append(dict(model=a['model'],language='ru',exact_active_scopes=curr,source_role_sha256=sha(b),
       source_linkage=a['pivot_watch'],status='documented_same_earlier_formative_no_model_split',
       separate_frequency_and_external_inventory_still_open=True))
 gg=collections.defaultdict(list)
 for b in g0.read_bytes().splitlines():
  x=json.loads(b)
  if x['lane']==lane and x['status']=='settled_same_earlier_frequentative_no_split':gg[x['model']].append((x,sha(b)))
 for m,rs in sorted(gg.items()):
  curr=live(m);scopes={y for x,h in rs for y in x['scope']}
  if set(curr)!=scopes:
   changed.append(dict(model=m,status='prior_serial_review_requires_new_scope_audit'))
   continue
  for x,h in rs:
   for j in x['source_anchors']:require(digest(ger/j['file'])==j['sha256'],'German original printed role moved')
  good.append(dict(model=m,language='de',exact_active_scopes=curr,source_role_sha256=[h for x,h in rs],
     source_linkage=[x['rationale']for x,h in rs],status='documented_same_earlier_formative_no_model_split',
     separate_frequency_and_external_inventory_still_open=True))
 doc=out/f'{lane}-verified-retain-serial-models.jsonl'
 doc.write_text(''.join(canon(x)+'\n'for x in sorted(good,key=lambda r:r['model'])))
 receipt=dict(lane=lane,sqlite_sha256=digest(dbp),confirmed_retained_groups=len(good),reviewed_but_changed_groups=changed,
   source_role_sha256=digest(doc),rank_or_membership_changed=False,whole_index_complete_not_implied=True)
 (out/f'{lane}-verified-retain-serial-receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();checks(a.root,a.index,a.out,a.lane)
