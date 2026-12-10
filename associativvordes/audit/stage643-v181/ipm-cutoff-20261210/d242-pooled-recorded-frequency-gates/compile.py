"""Use pooled pinned original corpora for exact recorded upper bounds only."""
import argparse,decimal,gzip,hashlib,json,math,sqlite3
from pathlib import Path
D=decimal.Decimal; UP=decimal.ROUND_CEILING
E=Path(__file__).resolve().parent/'evidence'
RANKS=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'; A='stage643_original_cap_model_disposition'; CE='stage643_v181_reconciled_census'
K='en/bnc-clean2.lemmatized_spacy_ipm6.json'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def ck(x,m='exact proof gate'):
 if not x:raise ValueError(m)
def run(base,approved):
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def rlock(t,where,args):
  s,=db.execute(f'SELECT payload FROM {t} WHERE {where}',args).fetchone()
  return json.loads(s),[t,where,list(args),H(s)]
 def live(t,m):
  r,l=rlock(t,'model=?',(m,));q,z=rlock(POOL,'rank_table=? AND model=?',(t,m))
  w=q['documented_representative'];d,=(x for x in r['documented_candidates'] if x['lexeme']==w)
  one,=q['unbounded_or_overlapping_recorded_competitors']
  f=q['representative_F_lower']
  ck(q['status']=='recorded_competitor_not_strictly_bounded' and d['typed_frequency'] and d['F'][0]==f and not r['new_or_changed_model_competitor_coverage_requires_recheck'])
  ck(all(x['F'][1]<f for x in r['documented_candidates'] if x['lexeme']!=w))
  return dict(rank_table=t,model=m,winner=w,F=d['F'],live_rank_sha256=l[-1],live_q_sha256=z[-1],live_edges=q['recorded_competitors'],
    held_edge=one,recorded_only=True,coverage_complete=False,global_certified=False)
 def push(a,c,locks,z):
  old=a['live_edges'];e=a['held_edge']
  new=[x if x!=e else x[:3]+[c] for x in old];ck(max(x[-1] for x in new)<a['F'][0],'strict record domination')
  out.append({**a,'maximum_possible_F':max(x[-1] for x in new),'new_edges':new,'archive_locks':locks,'proof':z})
 def fs(x):return 100. if x is None else min(100.,100.*math.log1p(x)/math.log(301))
 de=json.loads((E/'de-web.json').read_bytes()); out=[]
 ck(de['targeted_recorded_only'] and de['no_lexical_or_sense_frequency_updates'] and not de['full_preprocessing_proven'])
 ck(de['denominator_from_D191']==1146309487 and de['native_rows_total']==14793403)
 for k,x in sorted(de['rows'].items()):
  cid=x['census_key'];_,cc=rlock(CE,'id=?',(cid,));ck(cc[-1]==x['census_sha256'],'literal V181 scope')
  for p in x['projections']:
   m=p['model'];t=p['rank_table'];a=live(t,m)
   ck(a['winner']==p['winner'] and a['F']==p['F'] and a['held_edge']==p['rival'] and a['live_rank_sha256']==p['rank_hash'] and a['live_q_sha256']==p['pool_hash'])
   sig=[rlock(z,'rank_table=? AND model=?',(t,m))[1] for z in sorted(p['archive_hashes'])]
   ck(all(z[-1]==p['archive_hashes'][z[0]] for z in sig))
   o=p['new_source_IPM'];prefix='de/'
   v=[o[prefix+z][1] for z in ('deu_lemma_rank_word_ipm_corrected.json','dlexdb.lemma.cleaned_ipm6.json','hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json','sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json')]
   up=math.fsum(fs(w)*(.30/math.fsum([.30]*3)) for w in (None if v[0] is None or v[1] is None else math.fsum(v[:2])/2,v[2],v[3]))
   ck(p['strict_recorded_dominance_with_D191_policy'] and up<a['F'][0] and v[3]<p['strict_web_threshold'])
   push(a,up,[cc]+sig,dict(original_exact_scope=k,new_source_upper=p['new_source_IPM'],prior=p['prior_source_IPM'],proof='de-web.json'))
 # Travel agency: a proof across the normative and subtitle categories. Leave the unknown web category at F=100.
 b=json.loads(gzip.decompress((E/'travel-bnc.json.gz').read_bytes()))
 sub=json.loads((E/'hermit.json').read_bytes())
 r=db.execute(f"SELECT id,payload FROM {CE} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')='travel agency\tnoun'").fetchall()
 (sid,p),=r;cens=json.loads(p); slot,=cens['slots']
 m='stage643:model:ag:en:latin-pivot:agens'
 ck(cens['v181_whole_typed_model']==m and slot['source'][1:4]==[98480,0,'9f53aa8c6a047069cb90cdd353b81c620c26ecb5248802070c2229b2f41f457f'],'exact frozen nominal head and plural')
 ck(not cens['supplementary_slots'] and slot['status']=='documented_formation_admission_separate')
 ck(b['source_sha256']=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and b['n']==13183627)
 ck(b['phrase_max_original']==sum(v[3] for v in b['doclength_intersections'])+sum(b['travel_agency_joined'].values()) and all(z[3]==min(z[1:3]) for z in b['doclength_intersections']))
 raw=approved.read_bytes();ck(hashlib.sha256(raw).hexdigest()=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f')
 n=lambda w:''.join(ch for ch in w.casefold() if ch.isalpha())
 extra=[(i,w,v) for i,a in json.loads(raw).items() for w,v in a.items() if n(w).startswith('travelagenc')]
 bnc=(D(b['phrase_max_original'])*1000000/95796123+sum(D(str(x[2])) for x in extra)).quantize(D('.000001'),rounding=UP)
 subs={x['source']:float(x['extra_conservative_union_IPM']) for x in sub.values()}
 ck(len(subs)==2 and all(db.execute('select sha256 from ipm_source where id=?',(x['source'],)).fetchone()==(x['approved_sha256'],) for x in sub.values()))
 f=math.fsum(fs(y)*(.30/math.fsum([.30]*3)) for y in (float(bnc),math.fsum(subs.values())/len(subs),None))
 for t in RANKS:
  a=live(t,m)
  old,k=rlock(A,'rank_table=? AND model=?',(t,m))
  q,=(v for v in old['external_blocker_source_intervals'] if v['candidate']=='travel agency\tnoun')
  ck(a['held_edge'][1]=='travel agency\tnoun' and q['F_upper']==a['held_edge'][-1] and all(x==[0,None] for x in q['nonpoint_sources'].values()))
  ck(old['recorded_competitors']==a['live_edges'],'identical complete recorded comparator set')
  push(a,f,[k,[CE,'id=?',[sid],H(p)]],dict(bnc_doc_length_upper=b['phrase_max_original'],bnc_ipm_upper=float(bnc),bc_positive='safe sum of constituent count minima in document-length bins, bins may merge essays but cannot shrink the bound',
    both_subtitle_union_caps=subs,unknown_web_preserved=True,prior=q['nonpoint_sources'],source='positive original two-source wordform envelopes; no assignment approved lexical point'))
 ck(len(out)==8)
 return dict(records=sorted(out,key=lambda a:(a['rank_table'],a['model'])),global_certified=False,scope='recorded only')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','approved'):p.add_argument(k,type=Path)
 a=p.parse_args();print(J(run(a.base,a.approved)))
