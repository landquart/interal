#!/usr/bin/env python3
"""Retrieve previously unindexed spelling loci from pinned dictionary, without assigning POS."""
import argparse,base64,collections,gzip,json,re
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from integrate_national_competitor_evidence import load
PINS={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
      'de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'}
def scan(lang,path,words):
 require(digest(path)==PINS[lang],'different full original dictionary edition')
 # Fast conservative prefilter; the original JSON string is parsed before any
 # exact headword status. A miss remains edition-specific, never exclusion.
 given=sorted({w for x in words for w in (x,x.lower(),x.upper(),x.capitalize(),x.title(),x.casefold())})
 terms=sorted({(json.dumps(w,ensure_ascii=a)[1:-1]).encode()for w in given for a in (True,False)})
 marker=re.compile(rb'"word"\s*:\s*"('+b'|'.join(map(re.escape,terms))+rb')"')
 wanted={q.casefold() for q in words};out=[];last=0
 with gzip.open(path,'rb') as z:
  for i,b in enumerate(z,1):
   last=i
   if not marker.search(b):continue
   j=json.loads(b);n=j['word']
   if j['lang_code']!=lang or n.casefold() not in wanted:continue
   out.append(dict(language=lang,word=n,documentary_source_POS=j['pos'],edition=PINS[lang],line=i,
      raw_sha256=sha(b.rstrip(b'\r\n')),raw_base64=base64.b64encode(b.rstrip(b'\r\n')).decode(),
      original_sense_coordinates=[dict(slot=k,id=x.get('id'),glosses=x.get('glosses',[]))for k,x in enumerate(j['senses'])],
      no_bare_scope_identity_or_POS_assigned=True))
 return out,last
def main():
 p=argparse.ArgumentParser()
 for k in ('bare','en','de','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 targets=collections.defaultdict(set)
 for x in load(a.bare):
  if x['provenance_status']=='no_physical_article_in_this_recovered_cache' and x['language'] in PINS:
   targets[x['language']].add(x['word'])
 all=[];report={};missing=[]
 for l,words in sorted(targets.items()):
  rows,last=scan(l,getattr(a,l),words);all.extend(rows)
  matches={q['word'] for q in rows};folded={z.casefold() for z in matches}
  report[l]=dict(requested_literal_heads=len(words),requested_exact_spelling_matches=len(words&matches),
    requested_case_only_heads=len({q for q in words-matches if q.casefold() in folded}),physical_records=len(rows),
    full_edition_sha256=PINS[l],physical_lines_scanned=last,no_scope_or_POS_transfer=True)
  missing.extend(dict(language=l,word=q,status='no_original_edition_literal_hit',no_exclusion=True)
                 for q in sorted(words)if q.casefold() not in folded)
 for n,data in [('physical-bare-lookup-only',all),('no-locus-in-edition-only',missing)]:
  f=a.out/(n+'.jsonl.gz');f.write_bytes(gzip.compress(''.join(canon(row)+'\n'for row in data).encode(),mtime=0))
 out=dict(bare_input_sha256=digest(a.bare),status_by_language=report,no_lexeme_hypothesis_closed=True,
  output_sha256s={z.name:digest(z)for z in sorted(a.out.glob('*.jsonl.gz'))})
 (a.out/'receipt.json').write_text(canon(out)+'\n');print(canon(out))
if __name__=='__main__':main()
