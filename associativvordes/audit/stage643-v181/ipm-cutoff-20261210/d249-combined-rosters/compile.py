"""Combine independently restored BNC and original UKWaC source bounds."""
import decimal,hashlib,json,math,sqlite3,sys,unicodedata
from pathlib import Path
D=decimal.Decimal; P=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def h(s):return hashlib.sha256(s).hexdigest()
M='stage643:model:'
R=('stage643_model_rank','stage643_working_rank')
O='stage643_owner_postroot_batch_model_split'
C='stage643_v181_reconciled_census'
Q='stage643_current_recorded_pool'
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'
U='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
A=tuple('stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'))
rawB,rawU=[x.read_bytes() for x in map(Path,sys.argv[2:4])]
assert h(rawB)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
assert h(rawU)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
db=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
for nm,v in ((S,rawB),(U,rawU)):
 assert db.execute('select sha256 from ipm_source where id=?',(nm,)).fetchone()==(h(v),)
def p(t,w,a):
 data,=db.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
 return json.loads(data),[t,w,list(a),h(data.encode())]
def c(k):
 cid,=db.execute(f"SELECT id FROM {C} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(k,)).fetchone()
 x,l=p(C,'id=?',(cid,)); assert not x['supplementary_slots']
 return x,l
def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
def n(s): return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
B=read(P/'evidence/bnc.json'); U0=read(P/'evidence/ukwac.json')
H={(x['word'],x['pos']):x for x in read(P/'evidence/heads.json')}
A0={w:D(str(v)) for row in json.loads(rawB).values() for w,v in row.items()}
A1={w:D(str(v)) for row in json.loads(rawU).values() for w,v in row.items()}
def up(t,den,extra):
 return (D(t)*1000000/den+sum(extra)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
def source(ref,prior,locks):
 w,pos=ref.split('\t'); ht=H[w,pos]; slot,=ht['senses']
 x,l=c(ref);z,=x['slots'];locks.append(l)
 assert z['status']=='prior_exact_scope_hold' and z['glosses']==slot['glosses'] and z['source'][1:]==[ht['line'],0,ht['raw_sha'],slot['id']]
 assert all(n(a['form']).startswith(w) for a in ht['forms'] if 'form' in a)
 hist,=(z.get('v156_exact_prior_holds',[])+z.get('holds',[])); ev,el=p(hist['table'],'model=? AND reference=? AND reading=?',(hist['model'],ref,hist['key']))
 assert el[-1]==hist['sha256'] and not ev['membership_admitted'];locks.append(el)
 b,u=B[w],U0[w];assert sum(min(r[1:]) for r in b['length_overlap'])==b['grouped_extra_upper']>0
 assert sum(r[2] for r in u['raw_exact'])==u['raw_count'] and any(n(r[1])==w for r in u['raw_exact'])
 nv=sum(b['direct'].values())+b['grouped_extra_upper']
 bp=up(nv,95796123,[v for s,v in A0.items() if w in n(s)])
 wp=up(u['raw_count'],1774340186,[v for s,v in A1.items() if u['filter'] in n(s)])
 ss=[v[1] for s,v in prior.items() if '/hermit_' in s]
 assert set(prior)=={S,U,*[s for s in prior if '/hermit_' in s]} and len(ss)==2 and prior[S]==prior[U]==[0,None]
 v=math.fsum([f(float(bp)),f(float(wp)),f(math.fsum(ss)/2)])/3
 return v,dict(prior=prior,UK_upper=float(wp),BNC_upper=float(bp),BNC_conservative_token_count=nv,UK_positive_literal_count=u['raw_count'],
  membership_and_scope_hold_unchanged=True,source_points_written=False)
cases=[
 ('ment:en:latin-pivot:dementia','ment:en:prefix:away:de',(149,),{'nondemented\tadj','pseudodementia\tnoun'},{'dementedly\tadv':'ment:en:prefix:away:de'}),
 ('voc:en:latin-pivot:provocatio','voc:en:prefix:forward:pro',(None,147),{'bronchoprovocation\tnoun'},
  {'provocable\tadj':'voc:en:prefix:forward:pro','unprovocative\tadj':'voc:en:latin-pivot:provocativus','provocativeness\tnoun':'voc:en:latin-pivot:provocativus'})]
rows=[]
for nm,old,revs,combine,other in cases:
 nm=M+nm;old=M+old; evs=[];eL=[];route={}
 for rev in revs:
  a,l=p(O if rev is None else O+'_history','legacy_model=?' if rev is None else 'legacy_model=? AND revision=?',(old,) if rev is None else (old,rev))
  assert a['authority']=='user_direct_correction' and not a['comparator_arrays_copied_to_children'] and a['no_historical_membership_or_frequency_mutation']
  evs.append(a);eL.append(l);route.update(a['exact_scope_routing'])
 for sid,nm2 in route.items():
  act,=db.execute('select model_id from binding where membership_id=?',(sid,)).fetchone();assert act==nm2
 for t in R:
  L=eL.copy();r,rl=p(t,'model=?',(nm,));q,ql=p(Q,'rank_table=? AND model=?',(t,nm))
  assert q['status']=='coverage_recheck_required' and not q['unbounded_or_overlapping_recorded_competitors'] and not q['recorded_competitors']
  assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and not r['open_external_competitors']
  w=q['documented_representative'];dd,=r['documented_candidates'];floor=q['representative_F_lower']
  assert dd['typed_frequency'] and dd['lexeme']==w and dd['F'][0]==floor
  archive=None
  for a in A:
   zz,ll=p(a,'rank_table=? AND model=?',(t,old));L.append(ll)
   if archive is None:
    archive=zz['recorded_competitors']; ff0={z['candidate']:z for z in zz['external_blocker_source_intervals']}
   assert zz['recorded_competitors']==archive
  # The second sustained owner event may preserve an updated branch but it cannot enlarge the original set.
  assert json.loads(evs[0]['original_rank'][t][1])['recorded_competitors']==archive
  for e in evs[1:]:assert set(map(tuple,json.loads(e['original_rank'][t][1])['recorded_competitors']))<=set(map(tuple,archive))
  assert all(x[0]=='external' for x in archive)
  assert {x[1] for x in archive if x[-1]>=floor}==combine|other.keys()
  alt={};limits=[]
  for x in archive:
   k=x[1]
   if k in combine:
    y=ff0[k];assert y['F_upper']==x[-1];v,z=source(k,y['nonpoint_sources'],L);alt[k]=z;limits.append(v)
   elif k in other:
    rr,ll=c(k);L.append(ll); destin=M+other[k]
    if k=='provocativeness\tnoun':
     ah=H['provocativeness','noun'];adv=rr['slots'][0]
     assert len(rr['slots'])==1 and adv['status']=='documented_formation_admission_separate'
     assert adv['source'][1:4]==[ah['line'],0,ah['raw_sha']]
     assert any('provocative' in v for v in adv['glosses'])
     b0,=db.execute('select model_id from binding where membership_id=?',('et11:membership:12680',)).fetchone();assert b0==destin
     assert H['provocative','adj']['line']==35608
    else:assert rr['v181_whole_typed_model']==destin and all(s['status']=='documented_formation_admission_separate' for s in rr['slots'])
    alt[k]={'separate_documented_branch':destin,'membership_unchanged':True}
   else:limits.append(x[-1])
  mx=max(limits);assert 0<=mx<floor
  rows.append(dict(rank_table=t,model=nm,winner=w,F=dd['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False,
   archive_locks=L,maximum_possible_F=mx,proof=dict(full_archived_roster=archive,exact_existing_evidence=alt)))
print(json.dumps({'records':sorted(rows,key=lambda a:(a['rank_table'],a['model'])),'recorded_only':True},ensure_ascii=False,sort_keys=True,indent=2))
