#!/usr/bin/env python3
"""Independent arithmetic and exhaustive ledger audit (does not call ranker)."""
import argparse,collections as C,gzip,json,math,sqlite3,hashlib
from pathlib import Path

def require(x,msg):
 if not x:raise ValueError(msg)
def read(p):
 with gzip.open(p,'rt') as f:
  for line in f:yield json.loads(line)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sql(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
W={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
def f_of(ipm,cfg):
 cats=C.defaultdict(list)
 for s,v in ipm.items():cats[cfg[s]['category']].append(v)
 weight=sum(W[k] for k in cats);out=[]
 for j in (0,1):
  out.append(min(100,sum(W[k]/weight*(100 if any(v[j] is None for v in rows) else min(100,100*math.log10(1+sum(v[j] for v in rows)/len(rows))/math.log10(301))) for k,rows in cats.items())))
 return out

def run(base,result):
 r=json.loads((result/'receipt.json').read_text());require(sha(base)==r['input_index_sha256'],'base lock')
 for n,h in r['output_hashes'].items():require(sha(result/n)==h,'output hash '+n)
 a=sql(base);b=sql(result/'index.sqlite');cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};proof={(x['lexeme'],x['source']):x for x in read(result/'applied-IPM-caps.jsonl.gz')};require(len(proof)==r['changed_source_pairs'],'proof census');n=0;unknown=C.Counter();pairs=C.defaultdict(dict);changed=0
 for i,s,lo,hi,pt,sp in b.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source order by 1,2'):
  ol,oh,op,os=a.execute('select ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone();require(lo>=ol and (pt,sp)==(op,os),'lower/point/spelling drift');require(oh is None or hi is not None and hi<=oh,'widened upper');q=proof.get((i,s));require((q is not None)==([lo,hi]!=[ol,oh]),'proof coverage');
  if q is not None:
   changed+=1;v=q['raw_envelope'];fl=q.get('surface_floor');require(q['prior_IPM']==[ol,oh] and q['IPM']==[lo,hi],'proof identity');u=oh;low=ol
   if v is not None:
    require(q['source_proof_sha256']==r['sources'][s]['sha256'] and v['approved_sha256']==cfg[s]['sha256'] and not v['original_absent'],'approved lock and present key');den=r['sources'][s]['proof']['normalizer'];cu=max(v.get('cutoff_floor_on_upper',0),sum(((z[-2]*10**12+den-1)//den)/1e6 for z in v['raw_buckets']),sum(z[1] for z in v['approved_broad_rows']));require(abs(v['IPM_upper']-cu)<1e-8,'original ceiling replay');u=min(cu,u) if u is not None else cu
   if fl is not None:
    require(fl['source_sha256']==cfg[s]['sha256'] and not fl['sense_IPM_certified'] and fl['lexeme']==i and fl['source']==s,'floor identity');raw=[v['row'] for v in fl['unambiguous_contributors']];require(len({v[0] for v in raw})==len(raw) and all(v in fl['all_contributors'] for v in raw),'floor unique contributors');lc=sum(v[3] for v in raw)*10**12//fl['den']/10**6;require(lc==fl['IPM_lower'],'floor count normalization');low=max(low,lc)
   require(abs(lo-low)<1e-8 and (hi==u or hi is not None and u is not None and abs(hi-u)<1e-8),'intersection')
  pairs[i][s]=[lo,hi];n+=1;unknown[s]+=hi is None
 require(n==56650 and changed==len(proof),'full frequency census');lex={};mismatch=0
 for i,l,lo,hi,p in b.execute('select id,language,F_lower,F_upper,payload from ipm_lexeme'):
  v=json.loads(p);require(v['IPM']==pairs[i] and set(pairs[i])=={s for s,x in cfg.items() if x['language']==l},'source roster');f=f_of(pairs[i],cfg);old=a.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();oldv=json.loads(old[2]);# Existing F constraints may be stronger than calculated envelope.
  if v!=oldv:
   for iv in [[old[0],old[1]]]+[iv for _,iv in v.get('legacy_F_constraints',[])]:f=[max(f[0],iv[0]),min(f[1],iv[1])]
   require(abs(lo-f[0])<1e-10 and abs(hi-f[1])<1e-10,'weighted F replay')
  require(lo>=old[0] and hi<=old[1] and lo<=hi,'F interval monotonicity');require(v['F']==[lo,hi],'F payload');lex[i]=[lo,hi]
 require(len(lex)==14440,'lexeme census');ex={(x['language'],x['word']):x for x in read(result/'external-spelling-bounds.jsonl.gz')};require(len(ex)==5897,'external census');
 for x in ex.values():require(abs(f_of(x['IPM'],cfg)[1]-x['F_upper'])<1e-10,'external F replay')
 internal={scope:u for scope,u in b.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')};stats=C.defaultdict(C.Counter);reasons=C.Counter();source_blockers=C.Counter();ledger=list(read(result/'model-dispositions.jsonl.gz'));seen=set()
 for z in ledger:
  tab,m=z['rank_table'],z['model'];require(tab in ('stage643_model_rank','stage643_working_rank') and (tab,m) not in seen,'ledger identity');seen.add((tab,m));p=json.loads(b.execute('select payload from '+tab+' where model=?',(m,)).fetchone()[0]);pool={x['lexeme']:lex[x['lexeme']] for x in p['documented_candidates']};require(all(x['F']==pool[x['lexeme']] for x in p['documented_candidates']),'rank frequency');floor=max((x[0] for x in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=floor);win=poss[0] if len(poss)==1 else None;require(poss==p['possible_documented_representatives']==z['possible_documented_representatives'] and win==p['documented_representative']==z['documented_representative'],'documented winner');q=[['external',w,u,min(u,ex[p['language'],w.split('\t',1)[0]]['F_upper'])] for w,u in p['open_external_competitors']]+[['internal',s,u,min(u,internal.get(s,u))] for s,u in p['open_internal_competitors']]+[['prior:'+k,ref,u,u] for k,ref,u in p['open_prior_competitors']];require(q==z['recorded_competitors'],'recorded pool census');holds=[v for v in q if v[-1]>=floor];require(holds==z['recorded_competitor_blockers'],'recorded blockers');strict=win if win and not holds and not p['new_or_changed_model_competitor_coverage_requires_recheck'] else None;require(strict==z['strict_recorded_representative']==p['strict_representative_within_documented_and_recorded_residual_pool'],'strict rank');stats[tab][z['status']]+=1
  if len(poss)>1:
   require({x['candidate'] for x in z['interval_envelope_witnesses']}==set(poss),'witness coverage')
   for x in z['interval_envelope_witnesses']:require(pool[x['candidate']][1]>=max(v[0] for i,v in pool.items() if i!=x['candidate']),'invalid envelope witness')
   if tab=='stage643_model_rank':
    us={s for i in poss for s,v in pairs[i].items() if v[1] is None};reasons['unknown_upper' if us else 'finite_overlap']+=1
    for s in us:source_blockers[s]+=1
 require(len(seen)==7431,'model ledger census');require(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');a.close();b.close();return dict(status='passed',source_pairs=n,lexemes=len(lex),changed_caps=changed,recorded_models=len(seen),external_spellings=len(ex),unknown_upper=sum(unknown.values()),rank_counts={k:dict(v) for k,v in stats.items()},overlap_reasons=dict(reasons),unknown_source_influence=dict(source_blockers),witness_scope='interval envelopes, not existence of a corpus distribution',production_changed=False,global_certified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('result',type=Path);a=p.parse_args();print(json.dumps(run(a.base,a.result),sort_keys=True,ensure_ascii=False))
