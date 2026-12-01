#!/usr/bin/env python3
"""Independent evidence/route checks and clean replay of exact source paths."""
import collections,hashlib,json,sqlite3,tempfile,time,os
from pathlib import Path
from full_carriers import O,sha,check,save
import transparent_paths as tp

def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def main():
 t=time.monotonic();rec=json.loads((O/'transparent-source-paths-receipt.json').read_text());rr=json.loads((O/'reopened-reference-evidence-receipt.json').read_text());a=O/'transparent-source-paths.sqlite';b=O/'reopened-reference-evidence.sqlite';check(sha(a)==rec['sha256'] and sha(b)==rr['sha256'],'addendum hashes')
 with ro(b) as d:
  check(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'reference integrity')
  for ed,n,h,raw in d.execute('select edition,line,raw_sha256,raw from source_article'):
   check(hashlib.sha256(raw).hexdigest()==h,'article bytes')
  for eid,ed,ln,slot,state,l,w,p,g,sl,sw,sp,gs,rs in d.execute('''select m.evidence,m.edition,m.line,m.slot,m.state,s.language,s.word,s.pos,s.gloss,a.language,a.word,a.pos,r.glosses,r.status from reading_match m join archive_scope s on s.id=m.scope join source_article a using(edition,line) join source_reading r using(edition,line,slot)'''):
   check((l,w,p)==(sl,sw,sp) and g and ' '.join(g.split()) in [' '.join(x.split()) for x in json.loads(gs)],'reading exact alignment')
   if state in ('exact_cited_reading','exact_unique_gloss_reading'):check(rs=='unmarked_reading','reading class')
  scope_matches=d.execute('select count(*) from reading_match').fetchone()[0]
  # The source records are separate from archive membership decisions.
  check(d.execute('select count(*) from archive_scope').fetchone()==(13240,),'original scopes')
 # Re-run the entire structural traversal with all prior source inputs unchanged.
 with tempfile.TemporaryDirectory(prefix='stage64-path-replay-',dir=O) as tmp:
  dst=Path(tmp)
  for rel in ['relation/relation-context.sqlite','native100/native.sqlite','experimental-index.sqlite','relation-formation-receipt.json','worklist-receipt.json','owner-decisions.json','registered-origin-routing.sqlite']:
   f=dst/rel;f.parent.mkdir(exist_ok=True,parents=True);os.link(O/rel,f)
  old=tp.O;tp.O=dst
  try:tp.main()
  finally:tp.O=old
  with ro(a) as d:
   d.execute('attach database ? as replay',((dst/'transparent-source-paths.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',))
   for table in ('explicit_edge','path','anchor_audit','meta'):
    for first,second in [('main','replay'),('replay','main')]:check(not d.execute(f'select * from {first}.{table} except select * from {second}.{table} limit 1').fetchone(),'clean replay differs '+table)
 receipt={'schema':'stage64-addendum-audit/1','original_source_and_archive_unchanged':True,'exact_source_articles_checked':rr['article_count'],'all_recorded_reading_matches_checked':scope_matches,'full_transparent_path_clean_replay':True,'equal_tables':['explicit_edge','path','anchor_audit','meta'],'source_path_witnesses':rec['witnesses_checked'],'candidate_census':rec['candidate_census'],'production_changed':False,'seconds':time.monotonic()-t}
 save(O/'addendum-audit.json',receipt);print(json.dumps(receipt,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
