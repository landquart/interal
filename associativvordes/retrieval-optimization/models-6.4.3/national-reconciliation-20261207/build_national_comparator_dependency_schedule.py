#!/usr/bin/env python3
"""Compute an exact, dual-projection documentary and representative work graph.

This is a routing graph. A dictionary record never gets an automatic admission,
a proved rank-only limit never removes a record from the morphology queue, and
different lexical senses or projections are not added together as completions.
"""
import argparse,collections,gzip,hashlib,json,re,sqlite3,unicodedata
from pathlib import Path
C=collections.Counter
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':'))
def lines(p):return gzip.open(p,'rb')
def rolekey(s):
 z=s['slot']
 if z.get('id'):return z['id']
 return f"{s['source_edition']}:{s['physical_line']}:{z['slot']}"
def gloss_tuple(g):
 # All source glosses, normalized Unicode and whitespace only. Deliberately
 # retain punctuation, order, labels, and case.
 if not isinstance(g,list) or not g or not all(isinstance(z,str)and z.strip()for z in g):return ()
 return tuple(' '.join(unicodedata.normalize('NFC',z).split())for z in g)
def aliases(index):
 # Ledger-stored same reading cross-references only. A proof with a separate
 # publisher example or a bare string cannot cover other lexical senses.
 from national_model_frequency_handoff import TABLES
 w=collections.defaultdict(set);g=collections.defaultdict(set)
 with sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True)as db:
  tables={t[0]for t in db.execute('select name from sqlite_schema')}
  for t in sorted(tables.intersection(TABLES)):
   for m,r,k,v in db.execute('select * from '+t):
    if not r or '\t' not in r:continue
    q=json.loads(v); u=q.get('underlying_source')or {}
    if not isinstance(u,dict):continue
    for b in (q,u,q.get('verification_scope')or {},u.get('physical_source_reading')or {},u.get('scope')or {}):
     if not isinstance(b,dict):continue
     for attr in ('dictionary_glosses','exact_gloss','source_glosses','glosses'):
      p0=gloss_tuple(b.get(attr))
      if p0:g[m,r,k].add(p0)
     p0=gloss_tuple((b.get('slot')or {}).get('glosses')) if isinstance(b.get('slot'),dict) else ()
     if p0:g[m,r,k].add(p0)
    # Stable dictionary sense ID is an exact declared link, not a homograph heuristic.
    for a in [u,u.get('scope')or {},q.get('verification_scope')or {}]:
     if not isinstance(a,dict):continue
     for k0 in ('id','source_sense','reading_key','exact_lexical_reading'):
      z=a.get(k0)
      if isinstance(z,str) and re.match(r'en-.+-(?:en|de|ru)-(?:noun|adj|adv|verb)-',z):
       w[m,r,k].add(z)
    if k.startswith('root-form-review:'):
     w[m,r,k].add(k.removeprefix('root-form-review:'))
 return w,g
def run(base,census,witness_receipt,out,dbs,coordinate_reuse,semantic_reuse=None):
 inherited=json.loads(witness_receipt.read_bytes())
 typed={}
 for b in lines(census):
  x=json.loads(b);typed[x['lane'],x['model'],x['reference']]=x
 joined=collections.defaultdict(list)
 coord_hash=sha(coordinate_reuse.read_bytes())
 for z in map(json.loads,lines(coordinate_reuse)):
  if z['do_not_repeat_same_review'] and z['no_rank_membership_frequency_or_identification_change']:
   joined[z['lane'],z['model'],z['reference']].append(z)
 semantic_pinned=collections.defaultdict(list);semantic_pin=None
 if semantic_reuse:
  data=semantic_reuse.read_bytes();semantic_pin=sha(data)
  for z in map(json.loads,data.splitlines()):
   if z['status']=='exact_semantic_cross_reference_only_not_new':
    semantic_pinned[z['lane'],z['model'],z['ref']].append(z)
 lanes={}; work=collections.defaultdict(list);exact_changed=0
 for lane in ('less','cond'):
  ali,glo=aliases(dbs[lane])
  with dbs[lane].open('rb') as f:di=hashlib.file_digest(f,'sha256').hexdigest()
  p=base/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  fi=base/lane/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'; mo=base/lane/f'{lane}-model-census.jsonl.gz'
  fp=sha(fi.read_bytes());mp=sha(mo.read_bytes()); pp=sha(p.read_bytes())
  models={x['model']:x for x in map(json.loads,lines(mo))}
  # Reconfirm witness use from exact current admitted model rows, not from stale
  # audit labels. Equality is never taken as domination.
  ws={}
  for m,a in models.items():
   v=sorted([x for x in a['documented_candidates'] if x['typed_frequency'] and x['F'][0]>0],key=lambda x:(-x['F'][0],x['lexeme']))
   if v:ws[m]=v[0]
  st=collections.defaultdict(C);n=0
  for i,b in enumerate(lines(p),1):
   n+=1;q=json.loads(b); f=q['family'];m=q['model'];lang=q['language']; kind=q['kind'];r=q['ref']
   qz=typed.get((lane,m,r)); kk=q['rank_ordinal']
   ts=bool(r and '\t' in r and kind=='external')
   old_loci=qz['source_readings']if qz and ts else []
   if qz and (qz['pool_sha256'],qz['rank_ordinal'])!=(q['pool_sha256'],kk):exact_changed+=1
   # Only physical reading-coverage lookup keys (not rank/pool witnesses) can be
   # transferred across versions; each flag is attached to current exact rank data.
   reviewed={x['reading_key']for x in q['proof_links']}
   for proof in q['proof_links']:reviewed.update(ali[m,r,proof['reading_key']])

   old_proofs={rolekey(s):s for s in old_loci}
   native={(s['source_edition'],s['raw_sha256'],s['physical_line'],s['slot']['slot'],s['slot'].get('id')):rolekey(s)for s in old_loci}
   approved_links={(l['table'],l['source_proof_sha256'])for l in q['proof_links']}
   previous_exact_coordinates=[]
   for c in joined[lane,m,r]:
    sig=c['source_sha256'],c['raw_sha256'],c['physical_line'],c['slot'],c['source_sense']
    if sig in native and any((v['table'],v['payload_sha256'])in approved_links for v in c['previous_exact_provenance']):
     reviewed.add(native[sig]);previous_exact_coordinates.append(native[sig])
   previous_semantic_coordinates=[]
   for b0 in semantic_pinned[lane,m,r]:
    s=b0['physical_source_reading'];z=s['slot'];h=b0['prior_exact_source_anchor']
    sig=s['source_edition'],s['raw_sha256'],s['physical_line'],z['slot'],z.get('id')
    if sig in native and (h['table'],h['source_proof_sha256']) in approved_links and native[sig] not in reviewed:
     reviewed.add(native[sig]);previous_semantic_coordinates.append(native[sig])
   from_gloss=set(); all_exact=collections.defaultdict(list)
   for rk,s in old_proofs.items():
    text0=gloss_tuple(s['slot']['glosses'])
    if text0:all_exact[text0].append(rk)
   for g in q['proof_links']:
    for text0 in glo[m,r,g['reading_key']]:
     match=all_exact.get(text0,[])
     if len(match)==1 and match[0]not in reviewed and not old_proofs[match[0]]['existing_proof_links']:
      from_gloss.add(match[0])
   # Only route to review of the pre-existing source receipt and any live open
   # scope. This is NOT a source identity or adjudicated first-formative join.
   reviewed.update(from_gloss)
   unmatched=[dict(source=s['source_edition'],line=s['physical_line'],raw_sha256=s['raw_sha256'],
              slot=s['slot']['slot'],stable_reading=s['slot'].get('id')) for k,s in old_proofs.items()if k not in reviewed and not s['existing_proof_links']]
   if kind=='external' and not ts: gate='legacy_spelling_requires_exact_lexeme_identity'
   elif kind!='external' and kind.startswith('prior:'):gate='archived_record_needs_exact_identity_or_protection_context'
   elif kind!='external':gate='internal_comparison_needs_relevant_approved_frequency_or_admissibility'
   elif not old_loci and not reviewed:gate='typed_native_original_locus_missing'
   elif unmatched:gate='typed_exact_source_reading_needs_scope_alignment'
   elif any(re.search(r'hold|conflict|unadjudicated|not_prove|deformation.*open|difference.*remain',g['classification'])for g in q['proof_links']):
    gate='localized_scope_has_documented_branch_or_identity_limit'
   elif q['proof_links']:gate='source_scopes_available_verify_exact_admission_and_frequency'
   else:gate='typed_lexical_identity_has_no_review_proof'
   w=ws.get(m);u=q['current_F_upper']; floor=q['confirmed_F_floor']
   if not q['comparator_can_affect_representative']:rank='already_outside_recorded_representative_priority'
   elif w and isinstance(u,(int,float)) and u<w['F'][0] and kind=='external':rank='math_witness_candidate_for_independent_priority_audit'
   else:rank='recorded_model_overlap_still_requires_work'
   c=st[lang];c['available_current_exact_comparisons']+=1;c[gate]+=1;c[rank]+=1;c['exact_gloss_retrieval_candidate_preexisting_proof_slots']+=len(from_gloss);c['existing_independently_reused_physical_slots']+=len(previous_exact_coordinates);c['independently_checked_earlier_semantic_cross_reference_slots']+=len(previous_semantic_coordinates)
   work[lang,m,kind,r].append(dict(lane=lane,exact_rank_ordinal=kk,exact_current_rank_export_line=i,exact_current_rank_export_line_sha256=sha(b),
       exact_current_model_pool_sha256=q['pool_sha256'],kind=kind,current_F_upper=u,representative_F_floor=floor,
       highest_confirmed_typed_lower=([w['lexeme'],w['F'][0]]if w else None),
       next_documentary_gate=gate,priority_candidate=rank,unlinked_physical_slots=unmatched,
       proof_count=len(q['proof_links']),exact_prior_ledger_coordinates_reused=sorted(previous_exact_coordinates),earlier_semantic_coordinate_cross_refs_reused=sorted(previous_semantic_coordinates),gloss_matched_prior_review_locators_not_identity=sorted(from_gloss),may_automatically_remove_or_admit=False,continue_morphology_independently=True))
  lanes[lane]=dict(input_exact_database_sha256=di,proof_aliases_pinned_by_exact_database=True,counts={k:dict(v)for k,v in sorted(st.items())},input_model_census_sha256=mp,input_active_frequency_sha256=fp,
                   input_exact_rank_export_sha256=pp,comparisons=n)
 result=[]
 for (lang,m,k,r),xs in work.items():
  ranking=sum(a['priority_candidate']=='recorded_model_overlap_still_requires_work'for a in xs)
  gaps=sum(len(a['unlinked_physical_slots'])for a in xs)
  focus=max((a['current_F_upper']-(a['highest_confirmed_typed_lower'][1]if a['highest_confirmed_typed_lower']else a['representative_F_floor']or 0)
     for a in xs if a['priority_candidate']=='recorded_model_overlap_still_requires_work'),default=-1)
  result.append(dict(language=lang,model=m,kind=k,reference=r,priority_key=[ranking,round(focus,8),gaps],
     candidate_grouping_not_lexical_equality=True,exact_model_scope_conservatively_kept=True,projections=xs))
 result.sort(key=lambda x:(tuple(-v for v in x['priority_key']),x['language'],x['model'],x['kind'],x['reference'] or ''))
 d=gzip.compress(''.join(canon(x)+'\n'for x in result).encode(),mtime=0)
 out.mkdir(parents=True,exist_ok=True)
 (out/'model-scoped-exact-comparator-dependency-worklist.jsonl.gz').write_bytes(d)
 receipt=dict(version=1,rows=len(result),lanes=lanes,old_physical_lookup_coordinates_with_changed_rank_context=exact_changed,
     original_lexical_census_sha256=sha(census.read_bytes()),previous_proof_coordinate_join_sha256=coord_hash,semantic_reuse_receipt_sha256=semantic_pin,separate_rank_priority_witness_receipt_sha256=sha(witness_receipt.read_bytes()),
     nonranking_witness_latest_snapshot_requires_independent_review=True,never_treat_grouping_as_lexeme_or_project_acceptance=True,
     worklist_sha256=sha(d),no_rank_admission_or_frequency_changes=True)
 (out/'model-scoped-exact-comparator-dependency-receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('export','census','witness-receipt','out','less','cond','coordinate-reuse'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--semantic-reuse',type=Path)
 a=p.parse_args();run(a.export,a.census,a.witness_receipt,a.out,{'less':a.less,'cond':a.cond},a.coordinate_reuse,a.semantic_reuse)
