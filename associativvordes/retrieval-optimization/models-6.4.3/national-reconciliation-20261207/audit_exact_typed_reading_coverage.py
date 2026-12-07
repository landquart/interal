#!/usr/bin/env python3
"""Index and compare all exact typed dictionary slots; never reuse spelling alone."""
import argparse,base64,collections,gzip,hashlib,json,re
from pathlib import Path
C=collections.Counter
PINS={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
      'de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',
      'ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def sources(lang,p,targets):
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 if h!=PINS[lang]:raise ValueError('original frozen edition mismatch: '+lang)
 heads={k[0] for k in targets};exact=collections.defaultdict(list);counts=C()
 if not heads:return exact,counts
 names=set()
 for w in heads:
  names.update(json.dumps(w,ensure_ascii=opt).encode()[1:-1] for opt in (True,False))
 # This filter matches physical bytes as an accelerator only; then exact
 # parsed language, original spelling and source-pos must all match.
 rx=re.compile(rb'"word"\s*:\s*"(' +b'|'.join(re.escape(q) for q in sorted(names))+rb')"')
 with gzip.open(p,'rb') as f:
  for i,s in enumerate(f,1):
   if not rx.search(s):continue
   j=json.loads(s);w=j.get('word');p0=j.get('pos');l=j.get('lang_code',j.get('lang-code'))
   if l!=lang or (w,p0) not in targets:continue
   ss=j.get('senses')or[]
   b=s.rstrip(b'\r\n')
   a=dict(word=w,pos=p0,line=i,raw_sha256=sha(b),source_sha256=h,formation_literal=j.get('etymology_text'),
          senses=[dict(slot=k,id=y.get('id'),glosses=y.get('glosses',y.get('raw_glosses',[])),
            tags=y.get('tags'),form_of=y.get('form_of'),alt_of=y.get('alt_of')) for k,y in enumerate(ss)])
   exact[w,p0].append(a)
   counts['matching_source_rows']+=1
   counts['source_slots']+=len(ss)
 return exact,counts
def run(export,inputs,out):
 import concurrent.futures
 evidence=[]; lookup=collections.defaultdict(set);pins={}
 for lane in ('less','cond'):
  p=export/lane/f'{lane}-exact-recorded-competition.jsonl.gz';pins[lane]=sha(p.read_bytes())
  for r in read(p):
   if r['kind']!='external' or not r['ref'] or '\t' not in r['ref']:continue
   lang=r['language'];w,pos=r['ref'].split('\t',1)
   lookup[lang].add((w,pos));evidence.append(r)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  pending={k:pool.submit(sources,k,p,lookup[k]) for k,p in inputs.items()}
  seen={};summary={}
  for k,v in sorted(pending.items()):
   items,n=v.result();seen[k]=items;summary[k]=dict(matching_heads=len(items),unique_typed_keys_requested=len(lookup[k]),**n)
 results=[];stats=collections.defaultdict(C)
 for r in evidence:
  l=r['lane'];lang=r['language'];w,p=r['ref'].split('\t',1); keys={s['reading_key']:s for s in r['proof_links']}
  src=seen[lang].get((w,p),[]);counts=stats[l,lang];summaryrows=[]
  counts['typed_comparisons']+=1
  if not src:counts['no_same_case_native_exact_head_at_approved_edition']+=1
  for a in src:
   for s in a['senses']:
    found=[]
    # Only immutable stable sense ID or the full original-edition, raw slot
    # position. Bare (line, slot) or unrelated hash paths do not establish identity.
    for k in (s['id'],f"{a['source_sha256']}:{a['line']}:{s['slot']}"):
     if k and k in keys:found.append(keys[k])
    c='direct_exact_reading_key_present' if found else 'no_direct_exact_reading_key_in_current_rank_export'
    counts[c]+=1
    summaryrows.append(dict(physical_line=a['line'],raw_sha256=a['raw_sha256'],source_edition=a['source_sha256'],
       formation_literal=a['formation_literal'],slot=s,scope_status=c,existing_proof_links=found))
  if src and summaryrows and all(x['scope_status']=='direct_exact_reading_key_present' for x in summaryrows):
   counts['all_physical_readings_have_direct_documentary_key']+=1
  results.append(dict(lane=l,model=r['model'],language=lang,kind=r['kind'],reference=r['ref'],rank_ordinal=r['rank_ordinal'],
     pool_sha256=r['pool_sha256'],source_readings=summaryrows,remaining_current_proofs_by_exact_row=r['proof_links'],
     different_readings_or_indices_not_assigned=False,unmatched_key_may_be_documented_by_other_scope_or_edition=True,
     not_a_lexical_admission_or_rank_result=True))
 out.mkdir(parents=True,exist_ok=True)
 d=gzip.compress(''.join(canon(x)+'\n'for x in results).encode(),mtime=0)
 (out/'typed-native-source-reading-coverage.jsonl.gz').write_bytes(d)
 final=dict(rank_export_sha256=pins,frozen_source_sha256=PINS,native_coverage=summary,
    counts=[[list(k),dict(v)] for k,v in sorted(stats.items())],output_sha256=sha(d),
    no_lexical_identity_for_bare_rows_or_final_acceptance=True)
 (out/'typed-native-source-reading-coverage-receipt.json').write_text(canon(final)+'\n');print(canon(final))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('export','en','de','ru','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.export,{'en':a.en,'de':a.de,'ru':a.ru},a.out)
