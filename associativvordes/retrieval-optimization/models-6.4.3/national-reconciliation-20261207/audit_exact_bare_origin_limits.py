#!/usr/bin/env python3
"""Read-only exact provenance coverage; no sense or POS inferred from spelling."""
import argparse,collections,gzip,hashlib,json,math,unicodedata
from pathlib import Path
C=collections.Counter
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def norm(s):return unicodedata.normalize('NFC',s)
def run(work,legacy,physical,out):
 incompletes=[v for v in read(work) if v['lookup_pos'] is None and v['needs_first_locus']]
 idx=collections.defaultdict(list); byword=collections.defaultdict(list)
 oldpins={};ppins={}
 for p in legacy:
  h=sha(p.read_bytes());oldpins[p.name]=h
  for z in read(p):
   id0=z['lane'],z['model'],z['reference']
   obs=[]
   for x in z['retained_old_observations']:
    obs.append(dict(word=x['documented_source_word'],pos=x['separate_documented_source_POS'],
        proof_scope=x['source_proof_scope'],old_source_record_sha256=x['old_spelling_observation_sha256'],
        physical=x['source_raw_scoped_loci']))
   idx[id0].append(dict(source=p.name,pin=h,raw_old_key=z['old_group_unit_sha256'],old_observations=obs))
 for p in physical:
  h=sha(p.read_bytes());ppins[str(p.parent.name)+'/'+p.name]=h
  for z in read(p):
   w=z['word']; lang=z['language']
   slot=dict(literal=w,pos=z['documentary_source_POS'],physical_line=z['line'],raw_sha256=z['raw_sha256'],
              edition=z['edition'],independent_source_coordinate=True,archive=str(p.parent.name)+'/'+p.name,archive_sha256=h)
   byword[lang,norm(w).casefold()].append(slot)
 rows=[];stats=C()
 for x in incompletes:
  lang,w=x['language'],x['word']
  found=byword[lang,norm(w).casefold()]
  exact=[v for v in found if norm(v['literal'])==norm(w)]; sides=[]
  for a in x['links']:
   if a['status']!='needs_exact_documentary_work':continue
   o=a['origin']
   # Other identity-bearing archival rows can be searched by explicit ID.
   # The spelling-only cohort may not reopen them or promote the adjacent key.
   id0=[o[k] for k in ('scope','sense','sense_id','lexeme','lexeme_id') if isinstance(o.get(k),str)]
   old=idx[a['lane'],a['model'],a['reference']]
   obs=[t for s in old for t in s['old_observations']]
   gate='archive_identity_receipt_requires_exact_join' if id0 else 'literal_evidence_only_no_identity_proof'
   if not id0 and any(t['proof_scope']!='spelling_only_not_lexical_identity' for t in obs):
    gate='other_old_proof_class_requires_review'
   sides.append(dict(lane=a['lane'],family=a['family'],model=a['model'],reference=a['reference'],kind=a['kind'],
       origin_exact_identifiers=id0,raw_queue_scope_sha256=a['record_sha256'],retrieval_gate=gate,
       old_source_witnesses=old,source_word=a['origin'].get('word'),keep_all_competitor_meanings_open=True))
   stats[lang,'origins:'+gate]+=1
  stats[lang,'remaining_bare_literal_lookups']+=1
  if exact:stats[lang,'has_same_spelling_independent_physical_locus']+=1
  elif found:stats[lang,'has_case_only_independent_physical_locus']+=1
  if any(s['origin_exact_identifiers'] for s in sides):stats[lang,'some_exact_archival_id_for_target']+=1
  if any(s['old_source_witnesses'] for s in sides):stats[lang,'some_spelling_only_legacy_witness_for_target']+=1
  rows.append(dict(language=lang,literal=w,lookups_exact=exact,lookups_case_only=[v for v in found if v not in exact],
      raw_pending_links=sides,lookup_preserves_inventory=True,no_PoS_sense_rank_or_membership_inferred=True))
 rows.sort(key=lambda x:(x['language'],x['literal']))
 b=gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0)
 out.mkdir(parents=True,exist_ok=True)
 (out/'remaining-bare-origin-limits.jsonl.gz').write_bytes(b)
 r=dict(worklist_sha256=sha(work.read_bytes()),legacy_inputs=oldpins,physical_inputs=ppins,output_sha256=sha(b),
       counts=[[list(k),v] for k,v in sorted(stats.items())],never_infer_unobserved_identity_or_close_research=True)
 (out/'remaining-bare-origin-limits-receipt.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--work',type=Path,required=True);p.add_argument('--legacy',nargs='+',type=Path,required=True)
 p.add_argument('--physical',nargs='+',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();run(a.work,a.legacy,a.physical,a.out)
