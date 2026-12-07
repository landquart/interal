#!/usr/bin/env python3
"""Find independent current typed comparisons for newly recovered archival spellings."""
import argparse,base64,collections,gzip,json
from pathlib import Path
from build_recovered_typed_handoff import get,save
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
def main():
 p=argparse.ArgumentParser()
 for k in ('recovered','handoff','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 s=a.recovered/'physical-bare-lookup-only.jsonl.gz'
 lock=json.loads((a.recovered/'receipt.json').read_text())
 require(digest(s)==lock['output_sha256s'][s.name],'new original source batch changed')
 lookup=collections.defaultdict(list);counts=collections.Counter();ranks={}
 for q,h in get(s):
  b=base64.b64decode(q['raw_base64'],validate=True);z=json.loads(b);n=q['word'];pos=q['documentary_source_POS'];l=q['language']
  require(sha(b)==q['raw_sha256'] and (z['lang_code'],z['word'],z['pos'])==(l,n,pos),'physical original scope drift')
  lookup[l,n+'\t'+pos].append(dict(source_record_locator_sha256=h,form_source=q['edition'],physical_line=q['line'],
                                  source_row_sha256=q['raw_sha256'],word=n,pos=pos,source_senses=q['original_sense_coordinates']))
 rows=[]
 for l in ('less','cond'):
  p=a.handoff/l/f'{l}-exact-recorded-competition.jsonl.gz';ranks[l]=digest(p)
  for q,h in get(p):
   if q['kind']!='external' or not q['ref'] or '\t' not in q['ref']:continue
   key=q['language'],q['ref'];obs=lookup.get(key)
   if not obs:continue
   status='existing_documentary_proof_preserved' if q['proof_links'] else 'independent_typed_scope_can_now_be_researched'
   counts[q['language'],status]+=1
   rows.append(dict(language=q['language'],lane=l,model=q['model'],reference=q['ref'],
                    rank_view_sha256=ranks[l],rank_ordinal=q['rank_ordinal'],exact_typed_rank_row_sha256=h,
                    rank_pool_sha256=q['pool_sha256'],full_rank_record=q,available_physical_records=obs,
                    status=status,no_bare_POS_or_semantic_identity_inferred=True,no_source_role_or_admission_inferred=True))
 rows.sort(key=lambda x:(x['status'],not x['full_rank_record']['comparator_can_affect_representative'],x['language'],x['model'],x['reference'],x['lane']))
 f=a.out/'independently_typed_hits_in_new_physical_source.jsonl.gz';save(f,rows)
 recap=dict(current_typed_projection_counts={l:{k:n for (c,k),n in sorted(counts.items())if l==c} for l in ('en','de','ru')},
            original_physical_source_pack=digest(s),current_typed_stream_hashes=ranks,
            output_sha256=digest(f),no_automatic_membership_or_rank_or_POS_assignment=True)
 (a.out/'receipt.json').write_text(canon(recap)+'\n');print(canon(recap))
if __name__=='__main__':main()
