#!/usr/bin/env python3
"""Post-build audit of reference spelling availability; no evaluation labels affect the index.
Retain all archive rows, not just hits. Neither spelling presence nor case-folded
matching certifies lexical identity, an etymological branch, or family membership.
"""
import collections, json, sqlite3, time, unicodedata
from full_carriers import O, R, sha, check, save

def main():
 t=time.monotonic();p=O/'full-carriers.sqlite';receipt=json.loads((O/'full-carriers-receipt.json').read_text());check(sha(p)==receipt['sha256'],'carrier lock')
 audit=O/'reference-carrier-rows.jsonl';d=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
 stats=collections.defaultdict(collections.Counter);seen=set();n=0;out=O/'reference-carrier-recovery.jsonl';tmp=out.with_suffix('.partial')
 with audit.open() as f,tmp.open('w') as w:
  for line in f:
   x=json.loads(line);check(x['id'] not in seen,'duplicate archival ID');seen.add(x['id']);lang=x['language'];lemma=unicodedata.normalize('NFC',x['lemma']);fold=lemma.lower()
   art=d.execute('select count(*) from article where language=? and word=?',(lang,lemma)).fetchone()[0]
   rd=d.execute("select count(*) from article a join reading r using(edition,line) where a.language=? and a.word=? and r.status='unmarked_reading'",(lang,lemma)).fetchone()[0]
   et=d.execute('select count(*) from etymdb where language=? and word=?',(lang,lemma)).fetchone()[0]
   af=d.execute('select count(*) from article where language=? and search_fold=?',(lang,fold)).fetchone()[0]
   ef=d.execute('select count(*) from etymdb where language=? and search_fold=?',(lang,fold)).fetchone()[0]
   y={**x,'all_dictionary_exact_articles':art,'all_dictionary_unmarked_exact_readings':rd,'all_etymdb_exact_rows':et,'all_dictionary_folded_articles':af,'all_etymdb_folded_rows':ef,'new_source_carrier_found':bool(af or ef),'recovered_after_missing_candidate_spelling':bool((af or ef) and not x['candidate_spelling_present']),'identity_or_membership_established':False}
   for k in ('overall',f"split:{x['split']}",f"language:{lang}"):
    c=stats[k];c['records']+=1;c['old_candidate_spelling_present']+=x['candidate_spelling_present'];c['old_dictionary_spelling_present']+=x['dictionary_spelling_present'];c['new_exact_dictionary']+=art>0;c['new_exact_unmarked_reading']+=rd>0;c['new_exact_etymdb']+=et>0;c['new_folded_source_union']+=bool(af or ef);c['recovered_missing_carrier']+=y['recovered_after_missing_candidate_spelling'];c['still_no_source_carrier']+=not(af or ef)
   w.write(json.dumps(y,ensure_ascii=False,sort_keys=True)+'\n');n+=1
 check(n==13240,'archived record count');tmp.replace(out);d.close()
 r={'schema':'stage64-full-carrier-reference-audit/1','carrier_sha256':receipt['sha256'],'reference_rows_sha256':sha(audit),'result_rows_sha256':sha(out),'counts':{k:dict(v) for k,v in sorted(stats.items())},'seconds':time.monotonic()-t,'membership_metrics':None,'note':'Archive coverage diagnostic; not family retrieval or scientific recall. Case-folded matches may be different lexemes. The index was built without selecting articles using reference data.'}
 save(O/'full-carrier-reference-audit.json',r);print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':main()
