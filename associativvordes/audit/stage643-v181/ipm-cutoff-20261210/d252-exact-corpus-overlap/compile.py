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
 'resembler':('simil:en:latin-pivot:simulo','noun',410502),
 'nonvocational':('voc:en:latin-pivot:uocatio','adj',227052),
 'contemporaneousness':('tempor:en:latin-pivot:contemporaneus','noun',178226),
 'heterozygously':('hetero:en:native-compound:zygote','adv',318409),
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
 d,l=payload(C,'id=?',(cid,))
 h0,=(v for v in H if v['word']==w and v['pos']==pos)
 assert h0['line']==rowno and len(d['slots'])==len(h0['senses'])
 assert d['v181_whole_typed_model']==m and d['source_articles']==1
 lsrc=[l]
 if w=='resembler':
  sp,=d['supplementary_slots']
  assert d['v158_alternate_source_census_key']==cid
  a0,l0=payload('stage643_v158_alternate_source_census','id=?',(cid,))
  src,=a0['source_articles']; alt,=src['slots']
  assert src['language']=='en' and src['pos']=='noun' and src['word']==w and src['etymology_templates'][0]['args']['id2']=='agent noun'
  assert src['exact_text_grammar_equivalent_primary_articles']==[d['slots'][0]['source'][:2]]
  assert alt['already_in_supplement'] and alt['alt_of'] is None and alt['form_of'] is None and alt['glosses']==sp['glosses']==d['slots'][0]['glosses'] and alt['source']==sp['source']
  lsrc.append(l0)
 else:assert not d['supplementary_slots']
 for ix,(z,sl) in enumerate(zip(d['slots'],h0['senses'],strict=True)):
  assert z['source'][1:]==[rowno,ix,h0['raw_sha'],sl['id']] and z['glosses']==sl['glosses']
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
 assert all(type(count) is int and count>0 for count in x['bnc_raw'].values())
 assert len({z[0] for z in x['uk_raw']})==len(x['uk_raw'])
 approved=[]
 for ix,k in enumerate(('bnc_approved','uk_approved')):
  aa=AA[ix];xx=x[k];expected={(r,w0):v for (r,w0),v in aa.items() if any(q in n(w0) for q in forms)}
  assert len(expected)==len(xx) and expected=={(r,w0):v for r,w0,v in xx}
  approved.append([v for _,_,v in xx])
 ums=J(P/'evidence/broadened-bnc.json')
 source_note={}
 if w=='nonvocational':
  t=J(P/'evidence/nonvocational-tight-split.json')
  assert t['left']==['non'] and t['right']==['vocational'] and t['source_sha256']==e['bnc_archive_sha256'] and t['lookup_sha256']==e['bnc_lookup_sha256']
  split_tokens=t['aggregated_min_upper']
  assert split_tokens==sum(min(z[1:]) for z in t['grouped_receipt'])==770
  countsB=x['bnc_raw']; assert not countsB
  approved_broad=list(approved[0]); stem='closed and linked adjective or exact two-piece support'
 else:
  uproof=ums[w]; stem=uproof['maximum_character_shell_only']
  assert all(stem in y for y in forms)
  assert sum(uproof['spellings'].values())==uproof['raw_shell_count']
  assert sum(min(z[1:]) for z in uproof['cooccurrence_bins'])==uproof['cooccurrence_upper_token_count']
  countsB=uproof['spellings'];split_tokens=uproof['cooccurrence_upper_token_count']
  assert all(k in countsB and countsB[k]==v for k,v in x['bnc_raw'].items())
  aa={w0:v for (_,w0),v in AA[0].items() if stem in n(w0)}
  if w in ('contemporaneousness','heterozygously'):
   mapping=({'contemporaneous':['contemporaneous'],'contemporaneously':['contemporaneously']} if w=='contemporaneousness' else
    {'heterozygote':['heterozygote','heterozygotes'],'heterozygous':['heterozygous'],'heterozygosity':['heterozygosity']})
   assert set(aa)==set(mapping) and sum(len(x) for x in mapping.values())==len({v for x in mapping.values() for v in x})
   ident=J(P/'evidence/bnc-overlap-lookup.json')
   assert ident['lookup_archive_sha256']==e['bnc_lookup_sha256']
   lookup_groups=ident['original_wordform_groups']
   for approved_form,attached in mapping.items():
    assert all(lookup_groups[v]==approved_form for v in attached)
    exact=D(sum(countsB[v] for v in attached))*1000000/95796123
    assert exact.quantize(D('.000001'),rounding=decimal.ROUND_HALF_UP)==D(str(aa[approved_form]))
   # The two lists have exactly the same raw corpus counts on these
   # controlled spelling/lookup groups. They are not independent token samples.
   approved_broad=[]
   source_note={'deduplicated_exact_approved_preimages':mapping,'rounds_back_to_every_matching_approved_count':True}
  else:approved_broad=list(aa.values())
 assert sum(countsB.values())+split_tokens>0
 broadUK=J(P/'evidence/broadened-uk.json')
 if w=='resembler':
  us=broadUK[w];assert us['filter']=='resembl'
  assert len({z[0] for z in us['raw_exact']})==len(us['raw_exact'])
  countsU={r[0]:r for r in us['raw_exact']}
  assert any(r[1]=='Branson-resembler' for r in countsU.values())
  ukad=[v for (_,k),v in AA[1].items() if 'resembl' in n(k)]
 else:
  countsU={r[0]:r for r in x['uk_raw']}
  assert any(n(z[1]) in forms for z in countsU.values())
  ukad=list(approved[1])
 Uextra=J(P/'evidence/uk-split.json')
 keys={'nonvocational':('vocational',),'resembler':('sembler',)}.get(w,())
 for name in keys:
  data=Uextra[name];assert data['raw_count']==sum(z[2] for z in data['raw'])
  assert sorted(data['approved'])==sorted([k,v] for (_,k),v in AA[1].items() if n(k)==name)
  assert math.isclose(data['approved_ipm_sum'],math.fsum(v for _,v in data['approved']))
  ukad.extend(v for _,v in data['approved'])
  for z in data['raw']:
   assert countsU.get(z[0],z)==z
   countsU[z[0]]=z
 bp=cap(sum(countsB.values())+split_tokens,95796123,approved_broad);up=cap(sum(y[2] for y in countsU.values()),1774340186,ukad)
 for t in R:
  r,rl=payload(t,'model=?',(m,));q,ql=payload(Q,'rank_table=? AND model=?',(t,m,))
  assert q['status']=='recorded_competitor_not_strictly_bounded' and not r['open_internal_competitors'] and not r['open_prior_competitors']
  assert not r['new_or_changed_model_competitor_coverage_requires_recheck']
  w0=q['documented_representative'];dd,=(v for v in r['documented_candidates'] if v['lexeme']==w0)
  assert dd['typed_frequency'] and dd['F'][0]==q['representative_F_lower']
  ar,al=payload('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,m))
  locks=[*lsrc,al]
  if w in ('resembler','nonvocational'):
   rr,xx=payload('stage643_exact_en_external_bnc_caps_d232','rank_table=? AND model=?',(t,m))
   assert rr['archived_unchanged'] and rr['current_comparators']==q['recorded_competitors']
   kinds={'resembler':{'assimilatory\tadj'},'nonvocational':{'prevocational\tadj','vocationalist\tnoun'}}[w]
   assert {z['ref'] for z in rr['proof']['frequencies']}==kinds
   for v in rr['proof']['frequencies']:
    z1,=(z for z in ar['recorded_competitors'] if z[1]==v['ref'])
    z2,=(z for z in q['recorded_competitors'] if z[1]==v['ref'])
    assert v['previous']==z1 and z2[:3]==z1[:3] and v['new_F_upper']==z2[-1]
   locks.append(xx)
  else:assert ar['recorded_competitors']==q['recorded_competitors']
  edge,=q['unbounded_or_overlapping_recorded_competitors']
  v,=(y for y in ar['external_blocker_source_intervals'] if y['candidate']==key)
  pr=v['nonpoint_sources']; assert v['F_upper']==edge[-1] and edge[:2]==['external',key]
  assert [k for k,y in pr.items() if y==[0,None]]==[S,U]
  subs=[a[1] for s,a in pr.items() if 'hermit_' in s];assert len(subs)==2 and len(pr)==4
  score=math.fsum([f(float(bp)),f(float(up)),f(math.fsum(subs)/2)])/3
  edges=[y if y!=edge else y[:3]+[score] for y in q['recorded_competitors']]
  mxx=max([y[-1] for y in edges]+[v['F'][1] for v in r['documented_candidates'] if v['lexeme']!=w0]);assert mxx<dd['F'][0]
  out.append(dict(rank_table=t,model=m,winner=w0,F=dd['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],held_edge=edge,new_edges=edges,maximum_possible_F=mxx,archive_locks=locks,
   recorded_only=True,coverage_complete=False,global_certified=False,proof={'finite_token_envelopes':{'BNC':float(bp),'UKWaC':float(up)},
    'original_BNC_compatible_tokens':countsB,'original_UKWaC_compatible_tokens':[countsU[i] for i in sorted(countsU)],'extra_BNC_split_token_upper':split_tokens,'extra_UK_split_spellings_charged':keys,'overinclusive_BNC_shell':stem,'spelling_inventory':x['spellings'],
    'archive_nonpoint_sources':pr,'all_other_recorded_and_documented_candidates_included':True,'source_points_written':False,'original_vs_approved_identity':source_note}))
print(json.dumps({'records':sorted(out,key=lambda a:(a['rank_table'],a['model'])),'recorded_only':True},ensure_ascii=False,sort_keys=True,indent=2))
