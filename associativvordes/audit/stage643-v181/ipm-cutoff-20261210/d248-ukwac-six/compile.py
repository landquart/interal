"""Conservative original-English-WaCky envelopes for frozen recorded comparisons."""
from pathlib import Path
import argparse,decimal,hashlib,json,math,sqlite3,sys,unicodedata
D=decimal.Decimal; P=Path(__file__).resolve().parent
def h(s):return hashlib.sha256(s).hexdigest()
M={
 'ascribable':('scrib:en:prefix:direction:ad','adj','ascribab'),
 'veritably':('ver:en:latin-pivot:ueritas','adv','veritab'),
 'laboriousness':('labor:en:latin-pivot:laboriosus','noun','laborious'),
 'gratuitousness':('grat:en:latin-pivot:gratuitus','noun','gratuitous'),
 'habitability':('habit:en:latin-pivot:habitabilis','noun','habitabilit'),
 'malevolently':('vol:en:latin-pivot:malevolens','adv','malevolen')
}
RANK=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'
S='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
W=.30
def j(p):return json.loads(p.read_bytes())
def n(s): return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
def run(base,approved):
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def p(t,w,a):
  data,=db.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
  return json.loads(data),[t,w,list(a),h(data.encode())]
 E=P/'evidence'; c=j(E/'controls.json'); ds=j(E/'denominator.json'); native=j(E/'target-source.json'); dictionary=j(E/'target-heads.json')
 assert c['all_133124_orthographic_transform_upper']['approved_larger']==0 and c['ascii_upper_independent']['approved_larger']==0
 assert sum(c['all_133124_orthographic_transform_upper'][k] for k in ('full_exact_matches','approved_smaller'))==133124
 dn,=ds['candidates']; assert dn==1774340186 and ds['all_exact_integer_roundtrip']=={str(dn):133124} and ds['file_rows']==133124 and ds['all_integer_denominators_bounded_by_original_mass']==2128165157 and ds['raw_count_implied_by_minimum']=={str(dn):100}
 assert native['source_asset_sha']=="d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4"
 assert native['source_body_sha']=="fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb"
 assert native['raw_total']==2128165157 and native['raw_rows']==10938989 and native['inferred_denominator']==dn
 raw=approved.read_bytes(); a=h(raw);assert a=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
 assert db.execute('select sha256 from ipm_source where id=?',(S,)).fetchone()==(a,)
 apro={w:D(str(v)) for row in json.loads(raw).values() for w,v in row.items()}
 assert len(apro)==133124
 def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
 rows=[]
 for word,(m0,pos,pattern) in M.items():
  m='stage643:model:'+m0; key=word+'\t'+pos
  t='stage643_v181_reconciled_census'
  cid,=db.execute(f"select id from {t} where json_extract(payload,'$.language')='en' and json_extract(payload,'$.reference')=?",(key,)).fetchone()
  cs,cl=p(t,'id=?',(cid,)); z,=cs['slots']
  assert cs['source_articles']==1 and not cs['supplementary_slots'] and cs['v181_whole_typed_model']==m
  d,=(x for x in dictionary if x['word']==word and x['pos']==pos); sl,=d['senses']
  assert z['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',d['line'],0,d['raw_sha'],sl['id']]
  assert z['glosses']==sl['glosses'] and z['status']=='documented_formation_admission_separate'
  assert not z['holds'] and not z.get('v156_exact_prior_holds')
  alts={'habitability':('habability','hababilit'),'laboriousness':('labouriousness','labourious')}
  keys=[(word,pattern)]+([alts[word]] if word in alts else [])
  allowed={term for term,_ in keys}
  pats={root for _,root in keys}
  covered=lambda z:any(root in n(z) for root in pats)
  for alias in allowed-{word}:
   secondary,=(x for x in dictionary if x['word'].casefold()==alias and x['pos']==pos)
   assert any(e.get('word','').casefold()==word for sl1 in secondary['senses'] for e in (sl1['alt_of'] or []))
  for d1 in dictionary:
   if d1['word'].casefold() in allowed or any(e[1]['word'].casefold() in allowed for e in d1['incoming']):
    if d1['word']!=word:assert covered(d1['word'])
    assert all(covered(x['form']) for x in d1['forms'] if 'form' in x and not set(x.get('tags',[]))&{'romanization','IPA'})
  def scanned(key,pat):
   z=native['targets'][key];assert z['filter']==pat and z['raw_count']==sum(x[2] for x in z['raw_exact'])
   return z['raw_exact']
  original={r[0]:r for term,pat in keys for r in scanned(term,pat)}
  cc=[original[j] for j in sorted(original)]
  cp={'raw_exact':cc,'raw_count':sum(x[2] for x in cc)}
  count=sum(x[2] for x in cp['raw_exact'])
  assert count==cp['raw_count'] and any(n(x[1])==word for x in cp['raw_exact']) and all(x[2]>0 for x in cp['raw_exact'])
  # Use an overinclusive union of complete literal original spelling buckets
  # and all approved neighbours, including any duplicated raw/approved mass.
  apk=[(u,v) for u,v in apro.items() if covered(u)]
  ipm=(D(count)*1000000/dn+sum(v for _,v in apk)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
  for t in RANK:
   r,rl=p(t,'model=?',(m,)); q,ql=p(POOL,'rank_table=? AND model=?',(t,m))
   w=q['documented_representative']; d0,=(x for x in r['documented_candidates'] if x['lexeme']==w)
   assert d0['typed_frequency'] and d0['F'][0]==q['representative_F_lower']
   assert q['status']=='recorded_competitor_not_strictly_bounded' and not r['new_or_changed_model_competitor_coverage_requires_recheck']
   assert not r['open_internal_competitors'] and not r['open_prior_competitors']
   docs=[x['F'][1] for x in r['documented_candidates'] if x['lexeme']!=w]
   assert all(x<d0['F'][0] for x in docs)
   ar,al=p('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,m))
   hit,=(x for x in ar['external_blocker_source_intervals'] if x['candidate']==key)
   orig,=q['unbounded_or_overlapping_recorded_competitors']
   locks=[cl,al]
   baseline=ar['recorded_competitors']
   have={tuple(x[:2]):x for x in q['recorded_competitors']}
   expect={tuple(x[:2]):x for x in baseline}
   assert not (have.keys()-expect.keys())
   drift={k for k,x in expect.items() if have.get(k)!=x}
   if word=='ascribable':
    item=('prior:archive_open','et11:membership:468')
    assert drift=={item} and item not in have
    p0,l=p('stage643_exact_disproved_archive_competitor','rank_table=? AND model=? AND scope=?',(t,m,item[1]))
    assert expect[item] in p0['previous_rank_and_pool_rows'] and p0['no_frequency_change'] and p0['no_membership_change']
    assert p0['scope_proof']['exact_archival_identity']['lexeme']['record']['original_spelling']=='festschrift'
    locks.append(l)
   elif word=='veritably':
    item=('internal','et11:membership:12425'); vkey=('external','veritas\tnoun')
    assert drift=={item,vkey} and item not in have
    p0,l=p('stage643_v9_internal_documented_rank_pruning','rank_table=? AND model=? AND scope=?',(t,m,item[1]))
    x0,l0=p('stage643_exact_en_external_bnc_caps_d232','rank_table=? AND model=?',(t,m))
    assert p0['old_edge']==expect[item] and p0['protection_unchanged'] and p0['prior_exact_review']['preferred_model']=='stage643:model:ver:en:latin-pivot:verax'
    assert x0['current_comparators']==q['recorded_competitors'] and x0['archived_unchanged']
    cf,=(z for z in x0['proof']['frequencies'] if z['ref']==vkey[1])
    assert cf['previous']==expect[vkey] and cf['new_F_upper']==have[vkey][-1]
    locks.extend([l,l0])
   else:assert not drift
   src=hit['nonpoint_sources']; assert orig[0:2]==['external',key] and hit['F_upper']==orig[-1] and [k for k,x in src.items() if x[1] is None]==[S]
   assert len(src)==4 and all(x[0]==0 for x in src.values())
   b,= [v[1] for k,v in src.items() if '/bnc-' in k]
   sub=[v[1] for k,v in src.items() if '/hermit_' in k]; assert len(sub)==2
   cap=math.fsum([f(b),f(math.fsum(sub)/2),f(float(ipm))])/3.0
   edges=[x if x!=orig else x[:3]+[cap] for x in q['recorded_competitors']]
   u=max([x[-1] for x in edges]+docs);assert u<d0['F'][0]
   rows.append(dict(rank_table=t,model=m,winner=w,F=d0['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
    live_edges=q['recorded_competitors'],held_edge=orig,new_edges=edges,maximum_possible_F=u,archive_locks=locks,
    recorded_only=True,coverage_complete=False,global_certified=False,proof={'orthographic_original_count':count,'publisher_rows':cp['raw_exact'],
    'approved_overlap_IPM':[[k,str(v)] for k,v in apk],'UK_orthographic_IPM_upper':float(ipm),'prior_IPM':src,'other_documented_F_uppers':docs,'global_transform_not_exact':True}))
 return {'records':sorted(rows,key=lambda x:(x['rank_table'],x['model'])),'global_certified':False,'scope':'recorded only'}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','approved'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args()
 print(json.dumps(run(a.base,a.approved),ensure_ascii=False,sort_keys=True,indent=2))
