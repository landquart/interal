"""Conservatively resolve two exact DE recorded rosters, not original score data."""
import argparse,decimal,hashlib,json,math,sqlite3
from pathlib import Path
D=decimal.Decimal; UP=decimal.ROUND_CEILING
E=Path(__file__).resolve().parent/'evidence'
RANKS=('stage643_model_rank','stage643_working_rank')
O='stage643_owner_postroot_batch_model_split'
POOL='stage643_current_recorded_pool'
A='stage643_original_cap_model_disposition'
CE='stage643_v181_reconciled_census'
K='de/deu_lemma_rank_word_ipm_corrected.json'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def ck(x,m='exact proof gate'):
 if not x:raise ValueError(m)
def run(base):
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def rlock(t,where,args):
  s,=db.execute(f'SELECT payload FROM {t} WHERE {where}',args).fetchone()
  return json.loads(s),[t,where,list(args),H(s)]
 def live(t,m):
  r,l=rlock(t,'model=?',(m,));q,z=rlock(POOL,'rank_table=? AND model=?',(t,m))
  w=q['documented_representative'];d,=(x for x in r['documented_candidates'] if x['lexeme']==w);f=q['representative_F_lower']
  ck(d['typed_frequency'] and d['F'][0]==f and not q['global_certified'] and not q['coverage_complete'],'current typed exact recorded floor')
  ck(all(x['F'][1]<f for x in r['documented_candidates'] if x['lexeme']!=w))
  return dict(rank_table=t,model=m,winner=w,F=d['F'],live_rank_sha256=l[-1],live_q_sha256=z[-1],live_edges=q['recorded_competitors'],
    prior_holds=q['unbounded_or_overlapping_recorded_competitors'],prior_status=q['status'],prior_coverage_flag=bool(r['new_or_changed_model_competitor_coverage_requires_recheck']),
    recorded_only=True,coverage_complete=False,global_certified=False)
 score=lambda x:100. if x is None else min(100.,100.*math.log1p(x)/math.log(301))
 out=[]
 q=load(E/'de-coverage-more/proof.json')
 for v in q:
  if not v['proved_exact_recorded_pool']:continue
  t=v['rank_table'];m=v['model']; a=live(t,m);old='stage643:model:fac:de:prefix:out:ex'
  ck(a['prior_status']=='coverage_recheck_required' and not a['prior_holds'] and a['prior_coverage_flag'])
  ck(a['live_rank_sha256']==v['current_rank_sha256'] and a['live_q_sha256']==v['current_pool_sha256'] and a['live_edges']==v['live_edges'])
  ck(v['maximum_possible_F']<a['F'][0] and a['winner']==v['winner'])
  ls=[]
  for k,h in sorted(v['old_archive_sha256'].items()):
   r,x=rlock(k,'rank_table=? AND model=?',(t,old));ck(x[-1]==h);ls.append(x)
  for k,h in sorted(v['owner_hashes'].items()):
   r,x=rlock(O+'_history','revision=? AND legacy_model=?',(int(k),old));ck(x[-1]==h);ls.append(x)
  for c in v['archived_edges']:
   if c.get('census_key'):
    _,x=rlock(CE,'id=?',(c['census_key'],));ck(x[-1]==c['census_sha256']);ls.append(x)
  for _,u in sorted(v['scope_routes'].items()):
   if 'route_sha256' not in u:continue
   _,x=rlock('stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',(u['revision'],u['scope']));ck(x[-1]==u['route_sha256']);ls.append(x)
  out.append({**a,'maximum_possible_F':v['maximum_possible_F'],'new_edges':a['live_edges'],'edge_change_count':0,
    'archive_locks':ls,'proof':'independently proven and preserved official archived Effekt comparator roster, not a candidate deletion'})
 # Regulo: original proven Leipzig wordform mass plus all approved shell rows, not a new approved IPM.
 evidence=load(E/'deu/proof.json')['deregulieren']; di=load(E/'deu/dictionary.json')
 ck(di['body_sha256']=='c743c71098b755e7a22716977f6b6de4048be1a143138db78b2065c42d2efe96' and di['word']=='deregulieren' and di['pos']=='verb')
 ck(all('deregulier' in x.casefold() for x in di['forms']) and evidence['source_transform_unknown'] and evidence['no_frequency_changes'])
 N=6434732
 source=hashlib.sha256((E/'deu/proof.json').read_bytes()).hexdigest()
 ck(evidence['native_count']==sum(s[2] for s in evidence['native'])==18,'original complete shell count')
 ck(sum(s[2] for s in evidence['native'] if s[1] in ('dereguliert','deregulierten'))==3,'positive actual documented inflected wordforms')
 raw=D(evidence['native_count'])*1000000/N; approved=sum(D(str(z[2])) for z in evidence['approved'])
 u=(raw+approved).quantize(D('.000001'),rounding=UP)
 m='stage643:model:regul:de:latin-pivot:regulo'
 (id,s),=db.execute(f"SELECT id,payload FROM {CE} WHERE json_extract(payload,'$.language')='de' AND json_extract(payload,'$.reference')='deregulieren\tverb'").fetchall()
 oldc=json.loads(s);sl,=oldc['slots']
 ck(oldc['v181_whole_typed_model']==m and not oldc['supplementary_slots'] and sl['source'][1:4]==[di['line'],0,di['body_sha256']])
 ck(db.execute('select sha256 from ipm_source where id=?',(K,)).fetchone()==('ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a',))
 for t in RANKS:
  a=live(t,m);hist,lock=rlock(A,'rank_table=? AND model=?',(t,m))
  ck(a['prior_status']=='recorded_competitor_not_strictly_bounded' and not a['prior_coverage_flag'] and hist['recorded_competitors']==a['live_edges'])
  edge,=a['prior_holds'];ck(edge[1]=='deregulieren\tverb')
  old,=[o for o in hist['external_blocker_source_intervals'] if o['candidate']==edge[1]]
  ck(old['F_upper']==edge[-1] and old['nonpoint_sources'][K]==[0,None])
  ss={**old['nonpoint_sources'],K:[0,float(u)]};prefix='de/'
  es=[ss[prefix+i][1] for i in ('deu_lemma_rank_word_ipm_corrected.json','dlexdb.lemma.cleaned_ipm6.json','hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json')]
  f=math.fsum(score(k)*(.30/math.fsum([.30]*3)) for k in (math.fsum(es[:2])/2,es[2],es[3]))
  new=[k if k!=edge else k[:3]+[f] for k in a['live_edges']];top=max(x[-1] for x in new)
  ck(top<a['F'][0],'strict domination after preserved original F floors')
  out.append({**a,'maximum_possible_F':top,'new_edges':new,'edge_change_count':1,'archive_locks':[lock,[CE,'id=?',[id],H(s)]],
              'proof':dict(native_source_shell=evidence['native_count'],approved_shell=str(approved),upper_for_recorded_scope=str(u),
                exact_positive_original_forms=3,new_source_upper=ss,prior=old['nonpoint_sources'],source_receipt=source,
                not_an_approved_lemma_IPM_point=True)})
 ck(len(out)==4)
 return dict(records=sorted(out,key=lambda a:(a['rank_table'],a['model'])),global_certified=False,scope='recorded only')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);a=p.parse_args();print(J(run(a.base)))
