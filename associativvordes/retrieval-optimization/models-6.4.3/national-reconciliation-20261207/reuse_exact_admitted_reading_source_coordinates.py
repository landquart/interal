#!/usr/bin/env python3
"""Identify already reviewed physical source slots; never remove a whole typed comparison."""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda a:hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
READING=re.compile(r'^([0-9a-f]{64}):(\d+):(\d+)$')
def run(n,stage,db,lane,out):
 p=n/f'active-handoff-v{stage}'/lane
 receipt=json.loads((p/f'{lane}-receipt.json').read_text())
 require(receipt['database_sha256']==digest(db),'exact current review DB drift')
 c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 query="""select m.id,m.sense_id,m.family,m.language,m.lexeme_id,f.word,b.model_id,m.payload
 from membership m join binding b on m.id=b.membership_id join ipm_lexeme f on f.id=m.lexeme_id
 where m.language in ('de','en','ru') and m.id like 's642:membership:%' order by m.id"""
 slots=collections.defaultdict(list)
 for s,si,f,l,li,w,m,b in c.execute(query):
  x=json.loads(b);s0=x.get('source',{}).get('published_binding')
  if not s0 or not s0.get('source_locus'):continue
  a=s0['source_locus']
  require(s0['id']==s and s0['sense_id']==si and s0['lexeme_id']==li and len(a)==5 and a[0]==l,'physical slot provenance does not identify exact current admission')
  _,src,line,raw,slot=a
  slots[l,f,src,line,slot].append(dict(documented_model=m,exact_current_scope=s,sense=si,lexeme=li,word=w,physical_raw_sha256=raw,live_payload_sha256=sha(b)))
 f=p/f'{lane}-exact-recorded-competition.jsonl.gz'
 require(digest(f)=={q['file']:q['sha256']for q in receipt['outputs']}[f.name],'rank query proof export bytes changed')
 out0=[];counts=collections.Counter()
 for b in gzip.open(f,'rb'):
  x=json.loads(b)
  if x['kind']!='external' or '\t' not in (x['ref']or''):continue
  w,pos=x['ref'].rsplit('\t',1)
  for proof in x['proof_links']:
   k=READING.fullmatch(proof['reading_key'])
   if not k:continue
   src,line,slot=k[1],int(k[2]),int(k[3])
   for scope in slots[x['language'],x['family'],src,line,slot]:
    a='same_live_model' if scope['documented_model']==x['model'] else 'different_live_model'
    relation='exact_reference_spelling' if scope['word']==w else 'comparison_spelling_and_live_word_not_equal'
    counts[a,relation]+=1
    out0.append(dict(lane=lane,exact_rank_row_sha256=sha(b),ranked_slot=dict(model=x['model'],pool_sha256=x['pool_sha256'],
         ordinal=x['rank_ordinal'],exact_typed_reference=x['ref'],F_upper=x['current_F_upper']),
       approved_current_physical_anchor=scope,model_relation=a,spelling_relation=relation,exact_same_source_edition_line_and_slot=[src,line,slot],
       role_proof=proof,not_an_external_comparator_retirement=True,can_skip_re_reading_this_one_source_slot_only=True,
       remaining_polysymy_lexical_identity_and_eligibility_not_inferred=True))
 d=out/f'{lane}-exact-existing-admitted-reading-reuse.jsonl.gz'
 d.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in out0).encode(),mtime=0))
 print(canon(dict(lane=lane,output_sha256=digest(d),database_sha256=receipt['database_sha256'],
   matched_independent_slot_links=[list(k)+[v]for k,v in sorted(counts.items())],
   exact_word_sense_model_and_frequency_redirects_added=0,does_not_close_morphology_coverage_or_competitor_inventory=True)))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','out','index'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 p.add_argument('--version',type=int,required=True)
 z=p.parse_args();z.out.mkdir(exist_ok=True,parents=True);run(z.root,z.version,z.index,z.lane,z.out)
