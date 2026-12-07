#!/usr/bin/env python3
"""Find original case-only dictionary retrieval candidates for exact cache misses.

A candidate remains untyped/unidentified until the original request's lexical
identity and orthography are independently shown; case and no match aren't decisions.
"""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
ED='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
RX=re.compile(rb'"word"\s*:\s*"((?:[^"\\]|\\.)*)"')
sha=lambda z:hashlib.sha256(z).hexdigest()
def run(source,cache,out):
 require(digest(source)==ED,'edition not the approved national dictionary artifact')
 with sqlite3.connect(cache.resolve().as_uri()+'?mode=ro',uri=True)as cb:
  original,=cb.execute("select value from meta where key='edition_sha256'").fetchone()
  require(json.loads(original)==ED,'source cache edition differs')
  wanted=collections.defaultdict(list)
  for w in cb.execute('select distinct word from target where not exists(select 1 from raw where raw.word=target.word) order by word'):
   z,=w;wanted[z.lower()].append(z)
  require(wanted,'no original candidate case retrieval misses')
 choices=collections.defaultdict(list);counts=collections.Counter()
 # Unicode upper/lower only, no ß=>ss/transliteration/hyphen equivalence.
 byraw={json.dumps(k,ensure_ascii=v).encode()[1:-1]for k in wanted for v in (False,True)}
 def possible(h):
  try:return h.decode('utf-8').lower().encode('utf-8')in byraw
  except UnicodeDecodeError:return False
 for line,b0 in enumerate(gzip.open(source,'rb'),1):
  a=RX.search(b0)
  if not a or not (possible(a[1]) or any(possible(m[1])for m in RX.finditer(b0,a.end()))):continue
  j=json.loads(b0);w=j.get('word');p=j.get('pos')
  if j.get('lang_code')!='de' or not isinstance(w,str) or w.lower() not in wanted:continue
  b=b0.rstrip(b'\r\n')
  for miss in wanted[w.lower()]:
   require(w!=miss,'an exact cache miss is not an exact dictionary absence')
   # "Might be" remains explicit: these lowercase keys may collapse actual lexical distinctions.
   choices[miss].append(dict(source_edition_sha256=ED,physical_line=line,raw_sha256=sha(b),original_head=w,original_pos=p,
      physical_readings=[dict(ordinal=i,gloss=s.get('glosses',[]),id=s.get('id'),alt_of=s.get('alt_of'),form_of=s.get('form_of'))
          for i,s in enumerate(j.get('senses',[]))],
      never_treat_retrieval_result_as_lexeme_identity_or_frequency=True))
 rows=[]
 for group,words in sorted(wanted.items()):
  for w in words:
   v=choices[w];counts['searched_missing_exact_heads']+=1
   counts['case_only_retrieval_targets_available'if v else 'no_case_only_locator']+=1
   counts['original_head_variants_physically_found']+=len(v)
   rows.append(dict(original_requested_head=w,role='case_only_source_retrieval_to_review'if v else 'exact_case_only_search_no_source',
      no_rank_or_membership_mutation=True,case_lower_not_model_or_identity=group,locators=v))
 out.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0))
 return dict(counts=dict(counts),cache_sha256=digest(cache),frozen_source_sha256=ED,
   worklist_sha256=digest(out),absence_absolute_not_inferred=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('source','cache','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();print(canon(run(a.source,a.cache,a.out)))
