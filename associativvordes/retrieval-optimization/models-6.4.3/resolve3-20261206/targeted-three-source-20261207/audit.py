#!/usr/bin/env python3
"""Independent numerical/provenance census of targeted three-source integration."""
import collections as C,gzip,json,math,sqlite3,hashlib,sys
from pathlib import Path
W={'subtitles':.3,'normative':.3,'web':.3,'mixed':.1}
def check(b,m):
 if not b:raise ValueError(m)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with gzip.open(p,'rt') as f:yield from map(json.loads,f)
def fcalc(iv,cfg):
 cats=C.defaultdict(list)
 for s,z in iv.items():cats[cfg[s]['category']].append(z)
 return [min(100,math.fsum(W[k]/sum(W[t] for t in cats)*(100 if any(x[j] is None for x in vs) else min(100,100*math.log10(1+math.fsum(x[j] for x in vs)/len(vs))/math.log10(301))) for k,vs in cats.items())) for j in (0,1)]
def expected(q):
 sid=q['source'];lo,hi=q['prior_IPM']
 if sid.startswith('ru/'):
  den=152944432;rr=q['all_locally_reconciled_contributors'];check(len({x['row'][0] for x in rr})==len(rr),'duplicate RU row');check(all(x['row'][3]==(2*x['row'][2]*10**12+den)//(2*den) for x in rr),'RU rounding');check(sum(x['row'][3] for x in rr)==round(q['approved_IPM']*1e6),'RU mass');mp={'noun':{'NOUN'},'verb':{'VERB','INFN'},'adj':{'ADJF','ADJS'},'adv':{'ADVB'}};check(all(x['unambiguous']==all(a==q['word'] and b in mp[q['pos']] for a,b in x['readings']) for x in rr),'RU reading');lo=max(lo,sum(x['row'][3] for x in rr if x['unambiguous'])/1e6)
 elif sid.startswith('en/'):
  den=q['normalizer'];rr=q['all_locally_reconciled_contributors'];u=[x['row'] for x in q['unambiguous_contributors']];check(len({x[0] for x in rr})==len(rr) and all(x in rr for x in u),'BNC rows');n=sum(x[3] for x in rr);check((2*n*10**12+den)//(2*den)==round(q['approved_IPM']*1e6) or sum(round(x[3]*1e12/den) for x in rr)==round(q['approved_IPM']*1e6),'BNC mass');lo=max(lo,min(sum(x[3] for x in u)*10**12//den/1e6,sum(x[3]*10**12//den for x in u)/1e6))
 elif sid.startswith('es/'):
  den=q['normalizer'];check(hi is None and q['forms'] and q['word'] in q['forms'] and len(q['head'])==2,'SLR scope');hi=(sum((n*10**12+den-1)//den for w,n in q['raw_buckets'])+sum(math.ceil(v*1e6) for w,v in q['approved_form_buckets'])+len(q['forms'])*((100*10**12+den-1)//den))/1e6
 else:raise ValueError(sid)
 return [lo,hi]
def run(base,external,result):
 r=json.loads((result/'receipt.json').read_text());check(sha(base)==r['input_index_sha256'] and sha(external)==r['external_input_sha256'],'inputs');
 for n,h in r['output_hashes'].items():check(sha(result/n)==h,'output hash '+n)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect((result/'index.sqlite').resolve().as_uri()+'?mode=ro',uri=True);cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};proof={(x['lexeme'],x['source']):x for x in read(result/'applied-IPM-bounds.jsonl.gz')};check(len(proof)==r['changed_source_pairs'],'proof census');pairs=C.defaultdict(dict);oldpairs={(i,s):(lo,hi,pt,sp) for i,s,lo,hi,pt,sp in a.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source')};n=0
 for i,s,lo,hi,pt,sp in b.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source'):
  ol,oh,op,os=oldpairs[i,s];check(lo>=ol and (pt,sp)==(op,os) and (oh is None or hi is not None and hi<=oh),'monotone/point');q=proof.get((i,s));check(bool(q)==([lo,hi]!=[ol,oh]),'proof coverage')
  if q:check(q['source_sha256']==cfg[s]['sha256'] and q['prior_IPM']==[ol,oh] and q['IPM']==[lo,hi] and expected(q)==[lo,hi],'proof arithmetic')
  pairs[i][s]=[lo,hi];n+=1
 check(n==56650,'frequency census');lex={};oldlex={i:(lo,hi,p) for i,lo,hi,p in a.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
 for i,l,lo,hi,p in b.execute('select id,language,F_lower,F_upper,payload from ipm_lexeme'):
  v=json.loads(p);ol,oh,op=oldlex[i];check(v['IPM']==pairs[i] and set(pairs[i])=={s for s,z in cfg.items() if z['language']==l} and lo>=ol and hi<=oh and lo<=hi and v['F']==[lo,hi],'lexeme F identity')
  if p!=op:
   f=fcalc(pairs[i],cfg)
   for iv in [[ol,oh]]+[z for _,z in v.get('legacy_F_constraints',[])]:f=[max(f[0],iv[0]),min(f[1],iv[1])]
   check(abs(f[0]-lo)<1e-10 and abs(f[1]-hi)<1e-10,'independent F')
  lex[i]=[lo,hi]
 check(len(lex)==14440,'lexeme census');ex={(x['language'],x['word']):x['F_upper'] for x in read(external)};check(len(ex)==5897,'external census');internal={scope:u for scope,u in b.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')};stats=C.defaultdict(C.Counter);seen=set()
 for z in read(result/'model-dispositions.jsonl.gz'):
  tab,m=z['rank_table'],z['model'];check((tab,m) not in seen,'duplicate model');seen.add((tab,m));p=json.loads(b.execute('select payload from '+tab+' where model=?',(m,)).fetchone()[0]);pool={x['lexeme']:lex[x['lexeme']] for x in p['documented_candidates']};check(all(x['F']==pool[x['lexeme']] for x in p['documented_candidates']),'rank frequency');floor=max((v[0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=floor);win=poss[0] if len(poss)==1 else None;check(poss==p['possible_documented_representatives']==z['possible_documented_representatives'] and win==p['documented_representative']==z['documented_representative'],'rank result');q=[['external',w,u,min(u,ex[p['language'],w.split('\t',1)[0]] )] for w,u in p['open_external_competitors']]+[['internal',s,u,min(u,internal.get(s,u))] for s,u in p['open_internal_competitors']]+[['prior:'+k,ref,u,u] for k,ref,u in p['open_prior_competitors']];check(q==z['recorded_competitors'],'external competitors');holds=[v for v in q if v[-1]>=floor];check(holds==z['unbounded_or_overlapping_recorded_competitors'],'blockers');strict=win if win and not holds and not p['new_or_changed_model_competitor_coverage_requires_recheck'] else None;check(strict==z['strict_recorded_representative']==p['strict_representative_within_documented_and_recorded_residual_pool'],'strict rank');stats[tab][z['status']]+=1
 check(len(seen)==7431 and b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'full audit');return dict(status='passed',frequency_pairs=n,lexemes=len(lex),proposals=len(proof),external_spellings=len(ex),model_dispositions=len(seen),rank_counts={k:dict(v) for k,v in stats.items()},conditional_only=True,global_certified=False)
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:])),ensure_ascii=False,sort_keys=True))
