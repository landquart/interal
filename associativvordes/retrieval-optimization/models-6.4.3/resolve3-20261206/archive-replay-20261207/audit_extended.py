#!/usr/bin/env python3
"""Independent numerical audit and diagnostic ambiguity certificates.
Witnesses are feasible under stored continuous per-lexeme intervals, not new corpus IPM evidence.
"""
import argparse,collections as C,itertools,json,math,sqlite3
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite
from apply_extended import PINS
from resolve_head_ipm import require
WEIGHTS={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
def fscore(src,values):
 c=C.defaultdict(list)
 for s,x in values.items():c[src[s]['category']].append(x)
 return sum(WEIGHTS[k]*min(100,100*math.log10(1+sum(v)/len(v))/math.log10(301)) for k,v in c.items())/sum(WEIGHTS[k] for k in c)
def same(a,b):return abs(a-b)<1e-8
def vector(src,p,high):
 # A finite 1,000,000 IPM bound already saturates the F transform.
 lo={s:x[0] for s,x in p['IPM'].items()};hi={s:x[1] if x[1] is not None else 1e6 for s,x in p['IPM'].items()};target=p['F'][int(high)];a,b=fscore(src,lo),fscore(src,hi)
 require(a<=target+1e-8 and b+1e-8>=target,'F outside source envelope')
 if same(a,target):return lo,a
 if same(b,target):return hi,b
 l,r=0.,1.
 for _ in range(64):
  t=(l+r)/2;x={s:lo[s]+t*(hi[s]-lo[s]) for s in lo};f=fscore(src,x)
  if f<target:l=t
  else:r=t
 require(same(f,target),'witness score');return x,f

def audit(base,external,result,lane,out):
 check(base,PINS[lane][0]);check(external,PINS[lane][1]);receipt=json.loads((result/'receipt.json').read_text());require(receipt['projection']==lane,'projection mismatch')
 for name,h in receipt['output_hashes'].items():check(result/name,h)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect((result/'index.sqlite').resolve().as_uri()+'?mode=ro',uri=True);require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');src={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};require(len(src)==23,'source count')
 oldlex={i:json.loads(p) for i,p in a.execute('select id,payload from ipm_lexeme')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};require(oldlex.keys()==lex.keys() and len(lex)==14440,'lexeme roster');old={(i,s):(lo,hi,pt,sp) for i,s,lo,hi,pt,sp in a.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source')};changed={(x['lexeme'],x['source']):x for x in gzread(result/'applied-IPM-bounds.jsonl.gz')};group={i:json.loads(p) for i,p in c.execute('select lexeme_id,payload from stage643_shared_head_identity')};n=0;point_changes=0
 for i,s,lo,hi,pt,sp in c.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source order by 1,2'):
  ol,oh,op,os=old[i,s];require(sp==os and lo>=ol and (oh is None or hi is not None and hi<=oh),'source bound widened or observation changed');require(op is None or op==pt,'prior point changed');require(lex[i]['IPM'][s]==[lo,hi],'payload mismatch');n+=1
  if (lo,hi)!=(ol,oh):
   p=changed[i,s];require(p['source_sha256']==src[s]['sha256'] and p['prior_IPM']==[ol,oh] and p['IPM']==[lo,hi],'evidence mismatch');require(p['sense_IPM_certified'] is False,'sense scope');require(pt is None or pt==lo==hi and p['lexical_point'],'point scope');require(bool(p['lexical_point'])==(pt is not None),'point mismatch');point_changes+=pt is not None and op is None
   from raw_pos_update import SOURCES,strata
   conf=SOURCES[s];require(p['raw_sha256']==conf['raw_sha'],'original lock');st=strata(conf,p['raw_rows'],sp);require(st is not None and {k:str(v) for k,v in sorted(st.items())}==p['raw_strata'],'raw reconciliation');require(all(c.execute('select lexeme_id from membership where id=?',(scope,)).fetchone()==(i,) for scope,_ in p['scope_proofs']),'scope identity');require(p['raw_tag']==conf['tags'][p['scope_proofs'][0][1]['pos']],'POS stratum');require(abs(float(st[p['raw_tag']])-hi)<=1e-6,'POS amount');require(any(q.get('new_verified_locators') for _,q in p['scope_proofs']),'new locator required');require(not p['lexical_point'] or bool(p['unique_POS_dictionary_head']),'head proof')
  else:require((i,s) not in changed,'no-op change')
 require(n==len(old)==56650 and len(changed)==receipt['changed_source_pairs'],'source roster')
 for i,v in lex.items():
  require(v['word']==oldlex[i]['word'] and v['language']==oldlex[i]['language'] and v['F'][0]>=oldlex[i]['F'][0] and v['F'][1]<=oldlex[i]['F'][1],'lexeme F drift')
  f0=fscore(src,{s:z[0] for s,z in v['IPM'].items()});f1=fscore(src,{s:z[1] if z[1] is not None else 1e6 for s,z in v['IPM'].items()});require(f0<=v['F'][0]+1e-8 and f1+1e-8>=v['F'][1],'F outside bounds');require(all(z[0]<=v['F'][0]+1e-8 and z[1]+1e-8>=v['F'][1] for _,z in v.get('legacy_F_constraints',[])),'legacy F drift')
  if i in group:require(all(lex[j]['IPM']==v['IPM'] and lex[j]['F']==v['F'] for j in group[i]['ids']),'head equality drift')
 ex={(x['language'],x['word']):x for x in gzread(external)};internal={m:u for m,u in c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')};stats={};witnesses=[];reason=C.Counter();rank_total=0
 for tab in ('stage643_model_rank','stage643_working_rank'):
  cnt=C.Counter();prev={mid:json.loads(p) for mid,p in a.execute('select model,payload from '+tab)}
  for mid,p in c.execute('select model,payload from '+tab+' order by model'):
   r=json.loads(p);pool={x['lexeme']:lex[x['lexeme']] for x in r['documented_candidates']};require({x['lexeme'] for x in prev[mid]['documented_candidates']}==pool.keys(),'candidate roster');require(all(x['F']==pool[x['lexeme']]['F'] for x in r['documented_candidates']),'rank frequency');floor=max((v['F'][0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v['F'][1]>=floor);win=poss[0] if len(poss)==1 else None;require(poss==r['possible_documented_representatives'] and win==r['documented_representative'],'rank mismatch');require(not prev[mid]['documented_representative'] or win==prev[mid]['documented_representative'],'winner regression');caps=[min(u,ex[r['language'],name.split('\t',1)[0]]['F_upper']) for name,u in r['open_external_competitors']]+[min(u,internal.get(scope,u)) for scope,u in r['open_internal_competitors']]+[u for _,_,u in r['open_prior_competitors']];strict=win if win and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and all(u<floor for u in caps) else None;require(strict==r['strict_representative_within_documented_and_recorded_residual_pool'] and not r['global_certified'],'recorded pool mismatch');cnt['unique']+=bool(win);cnt['overlap']+=len(poss)>1;cnt['empty']+=not poss;cnt['strict_recorded']+=bool(strict);rank_total+=1
   if tab!='stage643_model_rank' or len(poss)<2:continue
   # Exclude repeated spellings from the independent-coordinate witness class.
   # No claim of joint corpus realizability or assignment of hypothetical IPM to the index.
   words=[p['word'].casefold() for p in pool.values()];q=dict(model=mid,language=r['language'],possible_candidates=[dict(lexeme=i,word=pool[i]['word'],F=pool[i]['F']) for i in poss],diagnostic_only=True,not_corpus_frequency=True)
   if len(set(words))!=len(words):q['status']='repeated_spelling_joint_allocation_unresolved';reason[q['status']]+=1;witnesses.append(q);continue
   order=sorted(poss,key=lambda i:(-pool[i]['F'][1],i));low={i:vector(src,v,False) for i,v in pool.items()};scenarios=[]
   for i in order[:2]:
    high=vector(src,pool[i],True);assign={j:high if j==i else x for j,x in low.items()};mx=max(f for _,f in assign.values());w=[j for j,(_,f) in assign.items() if same(f,mx)];require(i in w,'counterexample winner');scenarios.append(dict(favored_lexeme=i,maximizers=sorted(w),F=mx,frequency_vectors={j:dict(IPM=ipm,F=f) for j,(ipm,f) in sorted(assign.items())}))
   q.update(status='two_distinct_unique_maxima' if all(len(x['maximizers'])==1 for x in scenarios) else 'possible_tied_maximum',scenarios=scenarios);reason[q['status']]+=1;witnesses.append(q)
  stats[tab]=dict(cnt)
 gzwrite(out/'ambiguity-witnesses.jsonl.gz',witnesses)
 r=dict(projection=lane,input_sha256=receipt['input_index_sha256'],result_sha256=receipt['output_hashes']['index.sqlite'],pairs=n,lexemes=len(lex),rank_records=rank_total,changed_pairs=len(changed),additional_lexical_points=point_changes,stats=stats,diagnostic_witness_counts=dict(reason),witness_scope='continuous stored intervals only; not new IPM observations and not proof of joint original corpus realizability',production_changed=False,global_certified=0,stage_completed=False,ambiguity_witness_sha256=sha(out/'ambiguity-witnesses.jsonl.gz'));(out/'audit.json').write_text(canon(r)+'\n');a.close();c.close();print(canon(r));return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--result',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();a.out.mkdir(exist_ok=False);audit(a.base,a.external,a.result,a.lane,a.out)
