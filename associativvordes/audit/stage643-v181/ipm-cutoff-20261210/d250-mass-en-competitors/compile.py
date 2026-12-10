"""Recompute all exact national recorded competitions supported by the mass source scan."""
import hashlib,json,math,sqlite3,sys,unicodedata,decimal
from pathlib import Path
D=decimal.Decimal; P=Path(__file__).resolve().parent
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'
U='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
C='stage643_v181_reconciled_census'; Q='stage643_current_recorded_pool'
R=('stage643_model_rank','stage643_working_rank')
p0,pb,pu=map(Path,sys.argv[1:]);db=sqlite3.connect(p0.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(p.read_bytes())
def h(s):return hashlib.sha256(s).hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
def payload(t,w,a):
 x,=db.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
 return json.loads(x),[t,w,list(a),h(x.encode())]
b=pb.read_bytes();u=pu.read_bytes()
assert h(b)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
assert h(u)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
for nm,v in ((S,b),(U,u)):assert db.execute('select sha256 from ipm_source where id=?',(nm,)).fetchone()==(h(v),)
e=J(P/'evidence/source-union.json'); H=J(P/'evidence/typed-heads.json')
cases={
 'soloistic':('sol:en:native-suffix:musician-agent:-ist','adj',304587),
 'interdependently':('inter:en:native-compound:dependent','adv',195297),
 'monocled':('ocul:en:prefix:one:mono','adj',150499),
 'numerologist':('numer:en:native-compound:logie','noun',160506),
 'malefaction':('fac:en:latin-pivot:malefacio','noun',210918),
 'temporizer':('tempor:en:latin-pivot:temporare','noun',201013)
}
assert set(cases)<=set(e['records'])
assert e['bnc_archive_sha256']=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert e['uk_archive_sha256']=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
assert e['uk_publisher_body_sha256']=='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'
assert e['bnc_lookup_sha256']=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
AA=[{(rank,key):v for rank,row in json.loads(x).items() for key,v in row.items()} for x in (b,u)]
def cap(count,den,values):return (D(count)*1_000_000/den+sum(D(str(x)) for x in values)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
out=[]
for w,(m0,pos,rowno) in sorted(cases.items()):
 m='stage643:model:'+m0;key=w+'\t'+pos
 cid,=db.execute(f"SELECT id FROM {C} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(key,)).fetchone()
 d,l=payload(C,'id=?',(cid,));z,=d['slots']
 h0,=(v for v in H if v['word']==w and v['pos']==pos);sl,=h0['senses']
 assert h0['line']==rowno and z['source'][1:]==[rowno,0,h0['raw_sha'],sl['id']] and z['glosses']==sl['glosses']
 assert d['v181_whole_typed_model']==m and d['source_articles']==1 and not d['supplementary_slots']
 assert z['status']=='documented_formation_admission_separate' and not z.get('holds') and not z.get('v156_exact_prior_holds')
 x=e['records'][w]; forms=set(x['spellings'])
 assert x['not_a_frequency_assignment'] and [w,pos,rowno,h0['raw_sha']] in x['native_head_rows']
 assert all(n(t['form']) in forms for t in h0['forms'] if t.get('form'))
 seen={w}
 # Reapply documented reverse terms and their finite forms, including -iser.
 while True:
  another=[z2 for z2 in H if z2['word'] not in seen and any(v['word'].casefold() in seen for _,v in z2['incoming'])]
  if not another:break
  for v in another:
   assert n(v['word']) in forms and all(n(t['form']) in forms for t in v['forms'] if t.get('form'))
   seen.add(v['word'])
 assert x['bnc_split_grouped']==[None,[]]
 assert all(type(count) is int and count>0 for count in x['bnc_raw'].values()) and any(n(k) in forms for k in x['bnc_raw'])
 assert len({z[0] for z in x['uk_raw']})==len(x['uk_raw']) and any(n(z[1]) in forms and z[2]>0 for z in x['uk_raw'])
 approved=[]
 for ix,k in enumerate(('bnc_approved','uk_approved')):
  aa=AA[ix];xx=x[k];expected={(r,w0):v for (r,w0),v in aa.items() if any(q in n(w0) for q in forms)}
  assert len(expected)==len(xx) and expected=={(r,w0):v for r,w0,v in xx}
  approved.append([v for _,_,v in xx])
 splits={'soloistic':('istic',),'interdependently':('dependently',),'monocled':('ocled','cled')}
 sr=J(P/'evidence/split-replay.json')
 assert sr['source_hashes']==[e['bnc_archive_sha256'],e['bnc_lookup_sha256'],e['uk_archive_sha256']]
 countsB=dict(x['bnc_raw']);countsU={z[0]:z for z in x['uk_raw']}
 for k in splits.get(w,()):
  for token,count in sr['bnc'].get(k,{}).items():
   assert countsB.get(token,count)==count
   countsB[token]=count
  for rr in sr['web'].get(k,[]):
   assert countsU.get(rr[0],rr)==rr
   countsU[rr[0]]=rr
 tail_norm=set(splits.get(w,()))
 for ix,aa in enumerate(AA):
  approved[ix].extend(v for (_,w0),v in aa.items() if n(w0) in tail_norm and not any(q in n(w0) for q in forms))
 bp=cap(sum(countsB.values()),95796123,approved[0]);up=cap(sum(y[2] for y in countsU.values()),1774340186,approved[1])
 for t in R:
  r,rl=payload(t,'model=?',(m,));q,ql=payload(Q,'rank_table=? AND model=?',(t,m,))
  assert q['status']=='recorded_competitor_not_strictly_bounded' and not r['open_internal_competitors'] and not r['open_prior_competitors']
  assert not r['new_or_changed_model_competitor_coverage_requires_recheck']
  w0=q['documented_representative'];dd,=(v for v in r['documented_candidates'] if v['lexeme']==w0)
  assert dd['typed_frequency'] and dd['F'][0]==q['representative_F_lower']
  ar,al=payload('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,m))
  assert ar['recorded_competitors']==q['recorded_competitors']
  edge,=q['unbounded_or_overlapping_recorded_competitors']
  v,=(y for y in ar['external_blocker_source_intervals'] if y['candidate']==key)
  pr=v['nonpoint_sources']; assert v['F_upper']==edge[-1] and edge[:2]==['external',key]
  assert [k for k,y in pr.items() if y==[0,None]]==[S,U]
  subs=[a[1] for s,a in pr.items() if 'hermit_' in s];assert len(subs)==2 and len(pr)==4
  score=math.fsum([f(float(bp)),f(float(up)),f(math.fsum(subs)/2)])/3
  edges=[y if y!=edge else y[:3]+[score] for y in q['recorded_competitors']]
  mxx=max([y[-1] for y in edges]+[v['F'][1] for v in r['documented_candidates'] if v['lexeme']!=w0]);assert mxx<dd['F'][0]
  out.append(dict(rank_table=t,model=m,winner=w0,F=dd['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],held_edge=edge,new_edges=edges,maximum_possible_F=mxx,archive_locks=[l,al],
   recorded_only=True,coverage_complete=False,global_certified=False,proof={'finite_token_envelopes':{'BNC':float(bp),'UKWaC':float(up)},
    'original_BNC_compatible_tokens':countsB,'original_UKWaC_compatible_tokens':[countsU[i] for i in sorted(countsU)],'extra_split_spellings_charged':splits.get(w,()),'spelling_inventory':x['spellings'],
    'archive_nonpoint_sources':pr,'all_other_recorded_and_documented_candidates_included':True,'source_points_written':False}))
print(json.dumps({'records':sorted(out,key=lambda a:(a['rank_table'],a['model'])),'recorded_only':True},ensure_ascii=False,sort_keys=True,indent=2))
