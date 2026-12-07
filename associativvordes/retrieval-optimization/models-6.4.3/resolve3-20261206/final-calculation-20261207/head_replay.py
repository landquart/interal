#!/usr/bin/env python3
"""Extend exact lexical-head assignments using recovered archive POS and both locked inventories.
Same conservative uniqueness gate as prior stages; no spelling-only homonym allocation.
"""
import argparse,collections as C,json,sqlite3
from pathlib import Path
from full_scan import sha,check,canon,gzwrite,meet,recalc
from resolve_head_ipm import require,POS
from archive_pos import archive_rows,records_all,scope_pos,key
PINS={'less':'8b29638859a54b075fd56fb6d8e15f8e4df042b9b18c704a0d6ee9e1ea92a5f8','cond':'7b9f06a3ee0b8702f7cf61280cbf56c28f3e6dfe0994e6d381e53a97cb3d890c'}
def gate(l,w,rs,reverse,groups,ms,archive):
 if len(groups)!=1:return None,'multiple_lexeme_IDs'
 if reverse:return None,'reverse_inflection'
 if not ms:return None,'no_membership'
 by=C.defaultdict(list)
 for r in rs:by[r['edition']].append(r)
 if set(by)!={l,'en'} or any(len(x)!=1 for x in by.values()):return None,'nonunique_dictionary_head'
 if any(r['word']!=w or r['pos'] not in POS or r['alias'] or r['etymology_number'] not in (None,1) or not r['senses'] or any(t['alt'] or not t['glosses'] for t in r['senses']) for r in rs):return None,'competing_form_or_head'
 if len({r['pos'] for r in rs})!=1 or not any(r['etymology_present'] for r in rs):return None,'pos_or_etymology_conflict'
 q=[(s,scope_pos(p,rs,archive)) for s,p in ms]
 if any(x is None or x['pos']!=rs[0]['pos'] or not set(x['matched_records'])&{r['raw_sha256'] for r in rs} for _,x in q):return None,'scope_not_linked'
 return q,None

def run(base,folder,extra,archive_file,out,lane):
 check(base,PINS[lane]);c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);rec,locks,reverse=records_all([folder,extra],with_reverse=True);archive=archive_rows(archive_file);cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source')};lex={i:(l,w,json.loads(p)) for i,l,w,p in c.execute('select id,language,word,payload from ipm_lexeme order by id')};groups=C.defaultdict(set);ms=C.defaultdict(list);stats=C.Counter();proposals=[]
 for i,(l,w,v) in lex.items():groups[l,key(w)].add(i)
 for i,s,p in c.execute('select lexeme_id,id,payload from membership order by 1,2'):ms[i].append((s,json.loads(p)))
 for i,(l,w,v) in lex.items():
  if v.get('conflicts') or v.get('sense_IPM_certified'):continue
  q,reason=gate(l,w,rec.get((l,key(w)),[]),reverse.get((l,key(w))),groups[l,key(w)],ms[i],archive)
  if reason:stats[l+':'+reason]+=1;continue
  for sid,lo,hi,pt,p in c.execute('select a.source_id,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.lexeme_id=? order by a.source_id',(i,)):
   if pt is not None:continue
   o=json.loads(p);rows=o['exact_rows']+o['variant_rows'];require(o['source_sha256']==cfg[sid]['sha256'],'source lock');
   if len(rows)!=1 or key(rows[0][1])!=key(w):continue
   z=[rows[0][2]]*2
   try:z=meet([lo,hi],z)
   except ValueError:stats[l+':prior_conflict']+=1;continue
   if z==[lo,hi]:continue
   proposals.append(dict(lexeme=i,word=w,language=l,source=sid,source_sha256=cfg[sid]['sha256'],prior_IPM=[lo,hi],IPM=z,lexical_point=True,scope_proofs=q,unique_POS_dictionary_head=rec[l,key(w)],raw_exact_row=rows[0],scope='locked_unique_lexical_head_aggregate_not_sense_or_token_context',sense_IPM_certified=False,original_token_level_POS_certified=False,evidence_id=f'stage643-archive-unique-head:{i}:{sid}'));stats[l+':new_points']+=1
 out.mkdir(exist_ok=False,parents=True);gzwrite(out/'proofs.jsonl.gz',proposals);r=dict(input_sha256=sha(base),projection=lane,proofs=len(proposals),points=len(proposals),proof_sha256=sha(out/'proofs.jsonl.gz'),stats=dict(stats),dictionary_locks=locks);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r));c.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for n in ('index','dictionary-artifacts','extra','archive','out'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();run(a.index,a.dictionary_artifacts,a.extra,a.archive,a.out,a.lane)
