#!/usr/bin/env python3
"""Deduplicate source-specific evidence requests and keep all competing scopes.
No sampling, no automatic admissions, and no inferred point frequencies.
"""
import collections as C,json,sqlite3,sys
from pathlib import Path
from full_scan import canon,gzread,gzwrite,sha,MODEL_ALIASES
from resolve_head_ipm import require

def run(index,external,statuses,audit_path,out):
 c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True);ex={(v['language'],v['word']):v for v in gzread(external)};audit=json.loads(audit_path.read_text());held={x['model'] for x in audit['partition']['archive_only_models']};cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};scopes={s:(i,f,l) for s,i,f,l in c.execute('select id,lexeme_id,family,language from membership')};ranks={m:json.loads(p) for m,p in c.execute('select model,payload from stage643_model_rank')};orig=C.defaultdict(list)
 for mid,p in c.execute('select id,payload from model order by id'):orig[MODEL_ALIASES.get(mid,mid)].append((mid,json.loads(p).get('prior_frontier') or {}))
 statuses=list(gzread(statuses));require(len(statuses)==len(ranks),'status census');requests={};competitors={};rows=[];counts=C.Counter()
 def add(source,identity,kind,word,l,ipm,model):
  if ipm[1] is not None and ipm[0]==ipm[1]:return
  k=(source,kind,identity);q=requests.setdefault(k,dict(source=source,source_sha256=cfg[source]['sha256'],identity=identity,kind=kind,word=word,language=l,IPM=ipm,models=set(),required_observation='source_specific_lexical_or_POS_count' if kind=='lexical_identity' else 'source_specific_spelling_count_or_certified_upper'))
  require(q['IPM']==ipm and q['word']==word,'evidence identity drift');q['models'].add(model)
 def addlex(i,m):
  v=lex[i]
  for s,z in v['IPM'].items():add(s,i,'lexical_identity',v['word'],v['language'],z,m)
 def addword(l,w,m):
  x=ex.get((l,w))
  if x:
   for s,z in x['IPM'].items():add(s,w,'external_spelling',w,l,z,m)
  return bool(x)
 for q in statuses:
  m=q['model'];r=ranks[m];status=q['status'];scope='validation_archive_only' if m in held else 'development_or_owner'
  if m in held:
   require(status=='no_confirmed_candidate' and not r['documented_candidates'],'held model not empty');disposition='not_applicable_to_development_ranking';counts[disposition]+=1
  else:
   disposition=status;counts[disposition]+=1
   if status=='documented_intervals_overlap':
    for i in r['possible_documented_representatives']:addlex(i,m)
   if status!='unique_in_documented_and_current_recorded_pool':
    for kind,ref,_,u in q['unbounded_or_overlapping_recorded_competitors']:
     candidates=[]
     if kind=='external':
      w=ref.split('\t',1)[0];candidates=[dict(word=w,has_ledger=addword(q['language'],w,m))]
     elif kind=='internal' and ref in scopes:
      i,f,l=scopes[ref];addlex(i,m);candidates=[dict(lexeme=i,word=lex[i]['word'],scope=ref)]
     elif kind.startswith('prior:'):
      k=kind.split(':',1)[1]
      for origin,frontier in orig[m]:
       for j,v in enumerate(frontier.get(k,[])):
        if v.get('scope')!=ref or v.get('upper_F',100)<u:continue
        w=v.get('word');candidates.append(dict(origin_model=origin,ordinal=j,word=w,scope=ref,has_ledger=addword(q['language'],w,m) if w else False))
     key=(m,kind,ref,u);competitors[key]=dict(model=m,family=q['family'],language=q['language'],kind=kind,reference=ref,F_upper=u,possible_origins=candidates,required_review='family_membership_model_eligibility_or_strict_frequency_bound')
    if r['new_or_changed_model_competitor_coverage_requires_recheck']:counts['coverage_flags_including_overlaps']+=1
  rows.append(dict(model=m,family=q['family'],language=q['language'],scope=scope,disposition=disposition,documented_status=status,possible_documented_representatives=r['possible_documented_representatives'],strict_recorded_representative=q['strict_recorded_representative'],global_certified=False))
 out.mkdir(exist_ok=False,parents=True);jobs=[];per_source=C.Counter()
 for v in requests.values():
  v['models']=sorted(v['models']);v['affected_model_count']=len(v['models']);per_source[v['source']]+=1;jobs.append(v)
 jobs.sort(key=lambda x:(-x['affected_model_count'],x['source'],x['kind'],x['identity']));gzwrite(out/'source-evidence-requests.jsonl.gz',jobs);gzwrite(out/'remaining-recorded-competitors.jsonl.gz',sorted(competitors.values(),key=lambda x:canon(x)));gzwrite(out/'development-model-dispositions.jsonl.gz',rows)
 z=dict(index_sha256=sha(index),dispositions=dict(counts),unique_source_evidence_requests=len(jobs),source_requests_by_source=dict(per_source),recorded_competitor_rows=len(competitors),archive_only_models=sorted(held),scope='current recorded pool only; distinct source requests do not guarantee global candidate completeness',global_certified=False,stage_completed=False,outputs={p.name:sha(p) for p in sorted(out.iterdir())});(out/'receipt.json').write_text(canon(z)+'\n');print(canon(z));c.close()
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
