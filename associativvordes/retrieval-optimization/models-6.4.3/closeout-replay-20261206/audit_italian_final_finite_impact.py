"""Read-only, repeatable finite sensitivity for three exact decisions and disputed dedicare."""
from recover import *
from collections import defaultdict
repo=Path(sys.argv[1]);sys.path[:0]=[str(repo),str(repo.parent)]
from automatic_frequency import p_bounds, top_five_bounds
from model_frequency_proof_gate import select
before, after=map(Path,sys.argv[2:4]);db=DB(after/'index.sqlite')
new={x['scope']:x for n in ('seventeenth','eighteenth') for x in map(json.loads,gzip.open(T/f'it-{n}-1.gz','rt'))}
assert set(new)=={I(1383),I(4389),I(8575)}
def read_rank(p):
 return {x['model']:x for x in map(json.loads,gzip.open(p/'rank/model-audit.jsonl.gz','rt')) if x['language']=='it'}
orig,curr=map(read_rank,(before,after))
meta={}
for k in ('fac','flu','pac','dic'):
 f='et11:family:'+k
 def matching(q):return {m:x for m,x in q.items() if x['family']==f}
 baseline=matching(orig); current=matching(curr)
 def limit(scope,rows):return {m:x[1:] for m,t in rows.items() for x in t['residual'] if x[0]==scope}
 if k!='dic':
  key,=[x for x in new if new[x]['family']==f]
  r=new[key]; bound=db.execute('select model_id,F_lower,F_upper,typed_frequency from binding where membership_id=?',(key,)).fetchone()
  profile=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(r['lexeme'],)).fetchone()
  assert profile and ((not bound) or r['documented_model']==bound[0])
  dst=current.get(r['documented_model'])
  meta[k]={'scope':key,'lexeme':r['lexeme'],'applied_in_actual_after_snapshot':bool(bound),'target_model':r['documented_model'],
  'baseline_comparison':limit(key,baseline),'current_comparison':limit(key,current),'current_exact_F':profile[:2],
  'frequency_typed':bool(json.loads(profile[2])['typed_frequency']),
  'before_model_winner':baseline.get(r['documented_model'],{}).get('admitted_finite_winner'),
  'current_model_winner':dst.get('admitted_finite_winner') if dst else None,
  'actual_current_model_F':dst.get('finite_F') if dst else None,'actual_current_model_P':dst.get('finite_P') if dst else None,
  'actual_current_model_top5':dst.get('finite_top_five') if dst else None,
  'explanation':'A missing before model has no incumbent; a result is marked actual only when the exact binding exists. Other checkpoint deltas may change observed envelopes.'}
  continue
 scope=I(3736); le='et11:lexeme:3736'
 row=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(le,)).fetchone()
 assert row and not db.execute('select 1 from binding where membership_id=?',(scope,)).fetchone()
 assert db.execute('select 1 from residual where id=? and protected=1',(scope,)).fetchone() is None
 iv=row[:2]; typed=bool(json.loads(row[2])['typed_frequency'])
 def clean(x):
  members=[]
  for a in x['documented_lexemes']:
   lo,hi,p=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(a,)).fetchone()
   members.append(dict(scope=a,lexeme=a,model=x['model'],F=[lo,hi],confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=bool(json.loads(p)['typed_frequency']),excluded=False))
  floor=max((r['F'][0] for r in members if r['exact_lexeme_frequency']),default=0)
  rr=[s for s in x['residual'] if s[0]!=scope]; assert len(rr)+1==len(x['residual'])
  high=max([floor]+[r['F'][1] for r in members]+[s[1] for s in rr+x['outside_open']+x['outside_bounded']]+[s[2] for s in x['prior_open']])
  w=select(x['model'],members,True)['representative_lexeme']
  return {'F':[floor,high],'A':x['A'],'P':p_bounds([floor,high],x['A']),'admitted_finite_winner':w if not any(not s[2] for s in rr) else None,'captured_finite_winner':None,'globally_certified':False}
 hypotheses={}
 for option,target in [('immediate_prefix_if_dicare_pivot','stage643:model:dic:it:prefix:away:de'),('earlier_denominal_formative_if_root_pivot','scenario:dic:it:italic-dika-denominal')]:
  data={m:clean(x) for m,x in current.items()}; assert target not in data
  data[target]={'F':list(iv),'A':[0,100],'P':p_bounds(iv,(0,100)),'admitted_finite_winner':le if typed else None,'captured_finite_winner':None,'globally_certified':False,'candidate':le}
  top=top_five_bounds({m:x['P'] for m,x in data.items()})
  for m in data:data[m]['finite_top_five']=top[m]
  hypotheses[option]=data
 a,b=hypotheses.values()
 assert [v['P'] for v in a.values()]==[v['P'] for v in b.values()]
 meta[k]={'scope':scope,'lexeme':le,'exact_F':list(iv),'frequency_typed':typed,'existing_comparisons':limit(scope,current),'hypotheses':hypotheses,'choice_invariant':'Each gives a distinct single new model key and an identical numeric frequency and P envelope; neither gives a globally certified representative or top 5; existing dettare becomes a finite admitted leader after narrowing. The model identity contrast is genuine.',
  'source_links':['https://www.treccani.it/vocabolario/dedicare/','https://dipot.ulb.ac.be/dspace/bitstream/2013/159881/1/GLIEP3_Dupraz.pdf#page=10','https://publikationen.badw.de/en/000924308/000924308%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2005%2C1%20col.%200001%E2%80%930558%20%28d%E2%80%93deopto%29%7D.pdf#page=141']}
result={'stage':'6.4.3','language':'it','before_checkpoint':before.name,'after_checkpoint':after.name,'before_rank_sha256':F(before/'rank/model-audit.jsonl.gz'),'after_rank_sha256':F(after/'rank/model-audit.jsonl.gz'),
 'after_index_sha256':F(after/'index.sqlite'),'no_changes_in_this_analysis':True,'families':meta}
Path(sys.argv[4]).write_text(C(result)+'\n')
print(F(Path(sys.argv[4])))
