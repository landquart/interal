#!/usr/bin/env python3
"""Exact remaining first-formation adjudication, immutable prior review and F-only affected rank.
Research projection only. No owner changes, no IPM estimation or transfer.
"""
import argparse,collections,gzip,hashlib,json,sqlite3,sys,itertools
from pathlib import Path

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def psha(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def read(p):return list(map(json.loads,gzip.open(p,'rt')))
def write(p,rs):p.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in rs).encode(),mtime=0))
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
from resolve_25_specs import SPECS, OVERLAY
OPEN={'documented_preferred_conditional','documented_historical_alternatives','documented_heritage_disagreement'}
def run(a):
 assert sha(a.index)=='af529d46e4783f111a9354ecf7329f21f98758ffac2204c198edba29471f3c2e'
 assert sha(a.review)=='feb3b5ac0fa88922f40df6f0d09ead2cb379c55d50fdee789c679837dd10e589'
 assert sha(a.rank)=='ab54b252488a024c84fc677ab4cfded6adb4944009c59063d3bfedcd5d87ae97'
 sys.path.insert(0,str(a.engine));from apply_stage643_verified_increment import run as apply,bridge_registry,payload_sha
 a.out.mkdir();s=ro(a.index);owner=ro(a.owner);prior={x['scope']:x for x in read(a.review)};q={x['id']:x for x in read(a.queue)};assert sha(a.remaining)=='072d3aeb5f9b7c3a213179b5ead57111c0d4fc9eb566fe0d3b93a88f0be2a764';remaining={x['scope']:x for x in read(a.remaining)};assert len(remaining)==25 and all(prior[i]==x for i,x in remaining.items())
 lookup={i.split(':')[-1][:8]:i for i in remaining};assert len(lookup)==25 and set(lookup)==set(SPECS)|set(OVERLAY)
 # Validate pinned prior evidence if path exists and hash is declared.
 for x in remaining.values():
  for ref in x['source_evidence']:
   if isinstance(ref,dict) and 'path' in ref and 'sha256' in ref:
    p=a.engine/'closeout-replay-20261206'/ref['path'];
    if not p.is_file():p=a.engine/ref['path']
    if p.is_file():assert sha(p)==ref['sha256'],p
 bridges=bridge_registry();packet=[];ledger=[]
 for key,x in sorted(remaining.items()):
  short=key.split(':')[-1][:8]
  if short in SPECS:
   model,comp,chain,sources,reason=SPECS[short];mid='stage643:model:'+model;e=q[key];assert not e['protected']
   if key.startswith('s642:'):ident=json.loads(s.execute('select payload from intake_identity where id=?',(key,)).fetchone()[0]);proof={'exact_frozen_article_loci':ident['source_loci'],'intake_decision_id':ident['decision_id'],'intake_evidence_ids':ident['evidence_ids']}
   else:
    ident=json.loads(owner.execute('select payload from archival_diagnostic where id=?',(key,)).fetchone()[0]);proof={'archive_gloss':ident['gloss'],'exact_authorized_scope_locus':ident['locator']}
    if key in bridges:
     br=bridges[key];ident=json.loads(s.execute('select payload from intake_identity where id=?',(key,)).fetchone()[0]);proof.update(archive_gloss=br['archive_gloss'],archive_locus=br['archive_locus'],intake_decision_id=br['current_decision_id'],intake_evidence_ids=br['current_evidence_ids'])
   assert ident['sense_id']==x['sense'] and ident['lexeme_id']==x['lexeme']
   proof.update(chain=chain,documentary_sources=[{'source':p,'statement':v} for p,v in sources],reason=reason,prior_review=x,alternatives_retained=True,no_frequency_transfer=True,exclusive_historical_proof=False,adjudication_level="documented_working_preference")
   row=dict(e,scope=key,sense=x['sense'],authority='reviewed_exact_recipient_reuse_v1',documented_model=mid,documented_first_component=comp,first_component_proven=True,development_only=True,membership_changed=False,frequency_transferred=False,exact_identity_payload_sha256=payload_sha(ident),proof=proof)
   packet.append(row);new=dict(x,status='documented_binding_applied',model_choices=[mid],preferred_model=mid,retained_model_choices=x['model_choices'],exclusive_historical_proof=False,adjudication_level='documented_working_preference',reason=reason,source_evidence=x['source_evidence']+proof['documentary_sources']);ledger.append({'scope':key,'status':new['status'],'previous':x,'current':new,'first_component':comp,'binding_applied':True})
  elif short in OVERLAY:
   status,mid,comp,sources,reason=OVERLAY[short];new=dict(x,status=status,model_choices=(x['model_choices'] if status in OPEN else ([mid] if mid else [])),preferred_model=mid,retained_model_choices=x['model_choices'],exclusive_historical_proof=False,reason=reason,source_evidence=x['source_evidence']+[{'source':p,'statement':v} for p,v in sources]);ledger.append({'scope':key,'status':status,'previous':x,'current':new,'first_component':comp,'binding_applied':False,'owner_and_membership_unchanged':True})
  else:ledger.append({'scope':key,'status':x['status'],'previous':x,'current':x,'binding_applied':False})
 assert len(ledger)==25 and len(packet)==len(SPECS)
 write(a.out/'exact-packet.jsonl.gz',packet);write(a.out/'resolution-ledger.jsonl.gz',ledger)
 (a.out/'input-receipt.json').write_text(json.dumps({'sha256':sha(a.index)})+'\n')
 apply(a.index,a.out/'input-receipt.json',a.owner,a.queue,[(sha(a.out/'exact-packet.jsonl.gz'),a.out/'exact-packet.jsonl.gz')],a.out/'increment')
 d=sqlite3.connect(a.out/'increment/index.sqlite');d.execute('pragma foreign_keys=on');d.execute('create table direct_model_review_resolution_25(scope text primary key,status text not null,payload text not null) without rowid')
 for r in ledger:
  d.execute('insert into direct_model_review_resolution_25 values(?,?,?)',(r['scope'],r['status'],canon(r)))
  if r['current']!=r['previous']:d.execute('update direct_model_review set status=?,payload=? where scope=?',(r['status'],canon(r['current']),r['scope']))
 d.commit();assert d.execute('pragma integrity_check').fetchone()==('ok',);assert not d.execute('pragma foreign_key_check').fetchall()
 # Only affected models are re-ranked. Keep old external/previous lanes and no global claim.
 old={x['model']:x for x in read(a.rank)};new={**prior,**{r['scope']:r['current'] for r in ledger}};freq={i:(w,lo,hi,bool(t)) for i,w,lo,hi,t in d.execute("select id,word,F_lower,F_upper,json_extract(payload,'$.typed_frequency') from ipm_lexeme")};bound={r['scope'] for r in packet};closed={r['scope'] for r in ledger if r['status']=='documented_no_active_model_identity_mismatch'}
 bymid=collections.defaultdict(list)
 for r in packet:bymid[r['documented_model']].append(r)
 for mid in sorted(set(old)|set(bymid)):
  if mid not in old:
   r=bymid[mid][0];old[mid]={'model':mid,'family':r['family'],'language':r['language'],'documented_candidates':[],'open_internal_competitors':[],'open_external_competitors':[],'open_prior_competitors':[],'coverage_complete':False,'captured_representative_with_previous_coverage':None}
  x=old[mid];cs={r['lexeme']:r for r in x['documented_candidates']}
  for r in bymid[mid]:
   w,lo,hi,t=freq[r['lexeme']];cs[r['lexeme']]={'lexeme':r['lexeme'],'word':w,'F':[lo,hi],'typed_frequency':t}
  floor=max((r['F'][0] for r in cs.values()),default=0);poss=sorted(i for i,r in cs.items() if r['F'][1]>=floor);win=poss[0] if len(poss)==1 else None
  internal=[r for r in x['open_internal_competitors'] if r[0] not in bound|closed and r[1]>=floor];external=[r for r in x['open_external_competitors'] if r[1]>=floor];previous=[r for r in x['open_prior_competitors'] if r[1] not in bound|closed and r[2]>=floor]
  # New models have no previous competitor census. Explicitly forbid strict/captured certification.
  strict=bool(x.get('strict_representative_within_documented_and_recorded_residual_pool')==win and win and not internal and not previous)
  capture=bool(strict and x.get('captured_representative_with_previous_coverage')==win and not external)
  x.update(documented_candidates=[cs[i] for i in sorted(cs)],possible_documented_representatives=poss,documented_representative=win,strict_representative_within_documented_and_recorded_residual_pool=win if strict else None,captured_representative_with_previous_coverage=win if capture else None,open_internal_competitors=internal,open_external_competitors=external,open_prior_competitors=previous,coverage_complete=False,frequency_bounds=[floor,max((r['F'][1] for r in cs.values()),default=0)])
  if mid in bymid:x['new_binding_competitor_coverage_requires_recheck']=True
 # Filter conditional scenarios for resolved scopes, but retain original file as historical input.
 write(a.out/'model-review.jsonl.gz',[new[i] for i in sorted(new)]);write(a.out/'F-only-representatives.jsonl.gz',[old[m] for m in sorted(old)])
 write(a.out/'remaining-25.jsonl.gz',[r['current'] for r in ledger if r['status'] in OPEN])
 # Full equality of frozen relations, including old owner and frequency rows.
 for table in ('residual','owner_model_resolution','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source','direct_preferred_model','direct_model_review_resolution_58'):
  n=len(s.execute('pragma table_info('+table+')').fetchall());sql='select * from '+table+' order by '+','.join(map(str,range(1,n+1)))
  assert all(a==b for a,b in itertools.zip_longest(s.execute(sql),d.execute(sql),fillvalue=object())),table
 assert d.execute('select count(*) from binding').fetchone()[0]==s.execute('select count(*) from binding').fetchone()[0]+len(packet)
 counts=dict(collections.Counter(r['status'] for r in ledger));ranks={'models':len(old),'unique_documented':sum(bool(x['documented_representative']) for x in old.values()),'strict_recorded_pool':sum(bool(x['strict_representative_within_documented_and_recorded_residual_pool']) for x in old.values())};totals={t:d.execute('select count(*) from '+t).fetchone()[0] for t in ('binding','membership','model')};d.close();s.close();owner.close();receipt={'input_sha256':sha(a.index),'index_sha256':sha(a.out/'increment/index.sqlite'),'scope_counts':counts,'examined':25,'new_bindings':len(packet),'model_layer_outcomes_without_binding':sum(not r['binding_applied'] and r['status'] not in OPEN for r in ledger),'working_preference_bindings':len(packet),'cumulative_working_outcomes':58-sum(r['status'] in OPEN for r in ledger),'unique_historical_certification':False,'remaining':sum(r['status'] in OPEN for r in ledger),'rank_counts':ranks,'sqlite_counts':totals,'owner_decisions_changed':0,'source_IPM_changed':0,'A_P_top5_used':False,'stage_completed':False,'packet_sha256':sha(a.out/'exact-packet.jsonl.gz'),'ledger_sha256':sha(a.out/'resolution-ledger.jsonl.gz'),'review_sha256':sha(a.out/'model-review.jsonl.gz'),'rank_sha256':sha(a.out/'F-only-representatives.jsonl.gz')};(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n');print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','owner','review','rank','queue','engine','out','remaining'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
