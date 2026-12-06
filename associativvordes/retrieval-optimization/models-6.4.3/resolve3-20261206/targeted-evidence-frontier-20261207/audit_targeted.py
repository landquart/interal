#!/usr/bin/env python3
import argparse,collections as C,gzip,json,math,sqlite3,itertools,hashlib
from pathlib import Path
W={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
def check(x,m):
 if not x:raise ValueError(m)
def read(p):
 with gzip.open(p,'rt') as f:
  for line in f:yield json.loads(line)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def f_of(b,cfg):
 cats=C.defaultdict(list)
 for s,v in b.items():cats[cfg[s]['category']].append(v)
 wt=sum(W[k] for k in cats)
 return [min(100,sum(W[k]/wt*(100 if any(v[j] is None for v in rows) else min(100,100*math.log10(1+sum(v[j] for v in rows)/len(rows))/math.log10(301))) for k,rows in cats.items())) for j in (0,1)]
def run(base,external,result):
 r=json.loads((result/'receipt.json').read_text());check(sha(base)==r['input_index_sha256'] and sha(external)==r['input_external_sha256'],'input lock')
 for n,h in r['output_hashes'].items():check(sha(result/n)==h,'output hash '+n)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect((result/'index.sqlite').resolve().as_uri()+'?mode=ro',uri=True);cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};lex={i:(l,w,[lo,hi],json.loads(p)['IPM']) for i,l,w,lo,hi,p in b.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme')};ext={(x['language'],x['word']):x for x in read(external)};scope=dict(a.execute('select id,lexeme_id from membership'));n=0
 # This actual run found no additional frequency bound; ensure not one row drifted.
 check(r['changed_source_pairs']==0,'audit version requires no IPM change');check(a.execute('select * from ipm_lexeme_source order by 1,2').fetchall()==b.execute('select * from ipm_lexeme_source order by 1,2').fetchall(),'frequency drift');check(a.execute('select * from ipm_lexeme order by 1').fetchall()==b.execute('select * from ipm_lexeme order by 1').fetchall(),'lexeme drift')
 counts=C.Counter();qs=C.Counter();seen=set();targets=0;plans=0
 for z in read(result/'model-evidence-plans.jsonl.gz'):
  tab=z['rank_table'];m=z['model'];l=z['language'];check((tab,m) not in seen,'duplicate model');seen.add((tab,m));p=json.loads(a.execute('select payload from '+tab+' where model=?',(m,)).fetchone()[0]);pool={x['lexeme']:lex[x['lexeme']][2] for x in p['documented_candidates']};check(pool==z['frequency_bounds'],'F pool');floor=max((v[0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=floor);check(poss==z['possible_documented_representatives'],'possible pool');check(z['documented_representative']==(poss[0] if len(poss)==1 else None),'winner');check(z['hypothetical_only'] and not z['global_certified'],'scope');q=z['proof_frontier'];candidates=set()
  for plan in q['plans']:
   i=plan['candidate'];check(i in poss and i not in candidates,'plan candidate');candidates.add(i);cost=0;rr={}
   for e in plan['requirements']:
    j=e['lexeme'];check(j in poss and j not in rr,'plan identity');src=lex[j][3];cf={s:cfg[s] for s in src};t={s:list(v) for s,v in src.items()};check(e['pairs']==len(set(e['sources'])),'plan count');cost+=e['pairs'];side=e['direction'];check(side==('raise_lower' if j==i else 'lower_upper'),'plan direction');F=lex[j][2]
    for s in e['sources']:
     lo,hi=t[s];check(lo!=hi,'unnecessary point');v=lo if side=='lower_upper' else hi if hi is not None else max(lo,300*sum(x['category']==cf[s]['category'] for x in cf.values()));t[s]=[v,v]
    lo,hi=f_of(t,cf);value=max(F[0],min(F[1],lo)) if side=='raise_lower' else min(F[1],max(F[0],hi));check(abs(value-e['F'])<1e-8,'frontier endpoint arithmetic');rr[j]=value
   check(cost==plan['pairs'] and set(rr)==set(poss) and all(rr[i]>v for j,v in rr.items() if j!=i),'plan cannot prove strict choice even optimistically');plans+=1
  if len(poss)>1 and tab=='stage643_model_rank':check(q['minimum_pairs_optimistic']==min((p['pairs'] for p in q['plans']),default=None),'minimum reported');counts[str(q['minimum_pairs_optimistic'])]+=1
  for e in z['one_source_targets']:
   i=e['lexeme'];check(i in poss,'target lexeme');src=lex[i][3];F=lex[i][2];s=e['source'];v=e['IPM_threshold'];check(src[s]==e['existing_IPM'],'target prior');t={s:list(v) for s,v in src.items()};cf={s:cfg[s] for s in t}
   if e['direction']=='raise':
    check(v>src[s][0] and (src[s][1] is None or v<=src[s][1]),'lower threshold outside prior');t[s][0]=v;check(max(F[0],f_of(t,cf)[0])>max(x[1] for j,x in pool.items() if j!=i),'insufficient lower proof')
   else:
    check(v>=src[s][0] and (src[s][1] is None or v<src[s][1]),'upper threshold outside prior');t[s][1]=v;check(min(F[1],f_of(t,cf)[1])<max(x[0] for j,x in pool.items() if j!=i),'insufficient upper proof')
   targets+=1
   if tab=='stage643_model_rank':qs[i,s]+=1
  for e in z['recorded_targets']:
   i=e['lexeme'];s=e['source'];v=e['IPM_threshold'];src=ext[l,i.split(':',2)[2]]['IPM'] if i.startswith('external:') else lex[i][3];check(src[s]==e['existing_IPM'] and v>=src[s][0] and (src[s][1] is None or v<src[s][1]),'recorded target identity');t={s:list(v) for s,v in src.items()};t[s][1]=v;cf={s:cfg[s] for s in t};check(f_of(t,cf)[1]<floor+1e-9,'recorded competitor upper proof');targets+=1
   if tab=='stage643_model_rank':qs[i,s]+=1
 check(len(seen)==7431 and len(lex)==14440 and dict(counts)==r['minimum_optimistic_evidence_pairs'],'model census');qrows=list(read(result/'prioritized-source-queries.jsonl.gz'));check(len(qrows)==len(qs)==r['source_queries'] and all(len(q['requirements'])==qs[q['lexeme'],q['source']] for q in qrows),'dedup census');check(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');a.close();b.close();return dict(status='passed',models=len(seen),lexemes=len(lex),source_pairs=r['frequency_counts']['pairs'],optimistic_plans=plans,thresholds_checked=targets,deduplicated_queries=len(qrows),new_frequency_points=0,new_representatives=0,stage_completed=False,production_changed=False,global_certified=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('external',type=Path);p.add_argument('result',type=Path);a=p.parse_args();print(json.dumps(run(a.base,a.external,a.result),sort_keys=True,ensure_ascii=False))
