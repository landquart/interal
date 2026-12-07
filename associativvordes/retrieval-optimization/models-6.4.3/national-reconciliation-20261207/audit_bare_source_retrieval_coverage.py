#!/usr/bin/env python3
"""Locate physically recovered prior source observations without assigning a bare comparison an identity."""
import argparse,base64,collections,gzip,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from integrate_national_competitor_evidence import load
def main():
 p=argparse.ArgumentParser()
 for k in ('queue','recovered','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 s=a.recovered/'legacy-grouped-external-source-records.jsonl.gz'
 g=a.recovered/'legacy-grouped-external-provenance.jsonl.gz'
 source={}; direct=collections.defaultdict(list);folded=collections.defaultdict(list)
 for r in load(s):
  b=base64.b64decode(r['raw_base64'],validate=True);j=json.loads(b);n=j['word'];pos=j['pos'];l=j['lang_code']
  require(sha(b)==r['raw_sha256'] and l==r['language'],'exact physical source coordinate drift')
  k=(l,r['archive_sha256'],r['line']);require(k not in source,'duplicate exact byte record')
  src=dict(language=l,word=n,pos=pos,source_archive_sha256=r['archive_sha256'],line=r['line'],physical_sha256=r['raw_sha256'],
           original_numbered_senses=[dict(slot=i,id=x.get('id'),glosses=x.get('glosses',[]))for i,x in enumerate(j['senses'])])
  source[k]=src
  direct[l,n].append(src);folded[l,n.casefold()].append(src)
 old=collections.defaultdict(list)
 for q in load(g):
  if q['original_reference_POS'] is not None:continue
  files=[]
  for a0 in q['retained_old_observations']:
   for v in a0['source_raw_scoped_loci']:
    k=q['language'],v['source_sha256'],v['line']
    src=source[k];require(src['physical_sha256']==v['raw_sha256'],'old exact proof has a mismatched physical line')
    files.append(dict(source=src,retained_original_reading_numbers=v['dictionary_slots'],
       exact_literal_spelling_comparison=a0['exact_spelling_equals_comparator'],
       frozen_original_context_not_a_rank_identity=True))
  if files:old[q['lane'],q['language'],q['model'],q['reference']].append(dict(old_pool_sha256=q['exact_rank_pool_sha256'],
       old_rank_record_sha256=q['exact_rank_record_sha256'],old_rank_ordinal=q['rank_ordinal'],old_sources=files))
 rows=[];stats=collections.Counter()
 for q in load(a.queue):
  if not q['needs_first_locus'] or q['lookup_pos']:continue
  l,w=q['language'],q['word'];links=[]
  for o in q['links']:
   if o['status']!='needs_exact_documentary_work':continue
   p0=old[o['lane'],l,o['model'],w]
   links.append(dict(original_current_rank_link=o,physically_recovered_older_same_literal_scope=p0,
             exact_POS_sense_or_admission_not_shared_by_spelling=True))
  direct_src=direct[l,w]
  folded_src=[e for e in folded[l,w.casefold()] if e['word']!=w]
  if any(k['physically_recovered_older_same_literal_scope'] for k in links):k='physical_old_same_literal_model_context_available'
  elif direct_src:k='physical_exact_spelling_article_other_role_only'
  elif folded_src:k='physical_case_variant_article_not_same_identity'
  else:k='no_physical_article_in_this_recovered_cache'
  stats[l,k]+=1
  rows.append(dict(language=l,word=w,provenance_status=k,source_eligible_old_same_literal=direct_src,
          separate_case_nearby_not_equivalent=folded_src,rank_links=links,no_POS_identity_or_lexical_admission_inferred=True))
 rows.sort(key=lambda x:(x['language'],x['word']))
 f=a.out/'bare-literal-physical-locator-coverage.jsonl.gz'
 f.write_bytes(gzip.compress(''.join(canon(row)+'\n'for row in rows).encode(),mtime=0))
 out=dict(queue_sha256=digest(a.queue),original_source_packet=digest(s),original_provenance_packet=digest(g),output_sha256=digest(f),
  lane_grouped_by_literal_not_membership={l:{k:n for (c,k),n in sorted(stats.items())if l==c} for l in ('en','de','ru')},
  takeaway='physical article retrieval may be reused, but no bare comparator is called reviewed or safely excluded')
 (a.out/'receipt.json').write_text(canon(out)+'\n');print(canon(out))
if __name__=='__main__':main()
