#!/usr/bin/env python3
"""Freeze a model-blind 4000-occurrence reference frame; no predictions or reviews are accessed."""
import argparse,collections,hashlib,json,random
from pathlib import Path
import stage1_build as base
from draw_pilot import key as dig
SEED='interal-en-mixed-new-human-frame-v2-2026-12-20'

def run(corpus,old,prior,extra,pilot,results):
 cfg=corpus/'clean-manifest.json';m=json.loads(cfg.read_bytes()); olddocs={r['doc_id'] for r in json.loads(old.read_bytes()).values()}; ext={r['doc_id'] for r in json.loads(extra.read_bytes()).values()}; spot={r['opaque_ref'][0] for r in json.loads(prior.read_bytes()).values()};blocked=olddocs|ext|spot
 old_hashes={r['document_sha256'] for f in pilot.glob('pilot-*.json') for r in json.loads(f.read_bytes())}
 def allowed(q):return dig('en-mixed-2026-holdout',q['id'])%5==0 and q['id'] not in blocked and q['original_text_sha256'] not in old_hashes
 n=4000;k=40;t=collections.Counter();d=collections.Counter()
 for rec in m['blocks']:
    p=corpus/rec['filename'];assert base.strong(p)==rec['sha256']
    for row in base.zlines(p):
       if allowed(row):t[row['genre']]+=row['words'];d[row['genre']]+=1
 q={g:n*x//50_000_000 for g,x in base.TARGET.items()};assert sum(q.values())==n
 ranks={g:iter(sorted(random.Random(dig(SEED,g)).sample(range(t[g]),c))) for g,c in q.items()};next0={g:next(it,None) for g,it in ranks.items()}
 p0=collections.Counter();draws=collections.Counter();unique=collections.defaultdict(set);private={};packs=[[] for _ in range(k)]
 for rec in m['blocks']:
    for row in base.zlines(corpus/rec['filename']):
       g=row['genre'];a=next0[g];i=row['id'];u=row['text'];start=p0[g];count=row['words']
       if a is None or not allowed(row):continue
       p0[g]+=count
       if a>=start+count:continue
       matches=list(base.WORDS.finditer(u));assert len(matches)==count and i not in blocked
       while a is not None and a<start+count:
          f,z=matches[a-start].span(); l=max(0,f-112);r=min(len(u),z+112)
          while l and u[l-1].isalnum():l-=1
          while r<len(u) and u[r].isalnum():r+=1
          draws[g]+=1;c=g[:3]+'-new-%04d'%draws[g];pos=[f-l,z-l];case={'case':c,'genre':g,'text':u[l:r],'relative_target':pos,'surface':u[f:z]}
          unique[g].add(i);private[c]={'doc_id':i,'block':rec['block'],'raw_text_sha256':row['sha256'],'context_sha256':base.HASH(u[l:r].encode()),'context_start':l,'absolute_preliminary_word':[f,z],'genre':g}
          packs[(draws[g]-1)%k].append(case);a=next(ranks[g],None);next0[g]=a
 assert dict(draws)==q and len(private)==n and not any(next0.values())
 results.mkdir(parents=True,exist_ok=True); pp=[]
 for j,rs in enumerate(packs,1):
    it=results/f'fresh-human-{j:02}.json';base.put_json(it,rs);pp.append([it.name,base.strong(it),len(rs)])
 w=results/'positions-private.json';base.put_json(w,private);r={'locked_for_future_grading_only':True,'grading_not_started':True,'human_judgments_received':False,'private_contexts_published':False,'prior_diagnostic_documents_excluded':True,'source_manifest_sha256':base.strong(cfg),'seed':SEED,'isolated_source_fold':0, 'old_main_exclusion_bound':base.strong(old),'old_small_pilot_exclusion_bound':base.strong(prior),'expanded_dev_exclusion_bound':base.strong(extra),'positions_private_sha256':base.strong(w),
    'word_quota_by_genre':q,'available_word_pool_in_clean_isolated_fold':t,'available_doc_pool_by_genre':d,'actual_unique_source_documents_by_genre':{g:len(v) for g,v in sorted(unique.items())},'actual_total_unique_documents':sum(map(len,unique.values())),
    'sampling_limit':'Random preliminary word occurrences without replacement within proportional genre quotas (sample frame only); multiple occurrences from a source document are dependent. Before acceptance use document cluster-aware inference and report the small fiction document coverage separately.',
    'word_opportunities':n,'review_packets':pp}
 base.put_json(results/'selection-lock.json',r);print(base.dump({k:v for k,v in r.items() if k!='review_packets'}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('corpus','old','prior','extra','pilot','results'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();run(a.corpus,a.old,a.prior,a.extra,a.pilot,a.results)
