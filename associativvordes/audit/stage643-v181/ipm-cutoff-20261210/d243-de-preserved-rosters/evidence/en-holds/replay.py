"""Exact historic SEQU and FLEX recorded frontiers; no database or corpus mutation."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
src,frequency_dir=map(Path,sys.argv[1:]); rawget=json.loads
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(src)=='a1bd87d105409ec160e20ecef9a601c8e4a42b67d7c0368358e68b59c7fd4419'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
M='stage643:model:'
A=['stage643_'+i+'_disposition' for i in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
R='stage643_owner_postroot_batch_model_split'
V='stage643_v181_reconciled_census'
Q='stage643_current_recorded_pool'
ranks=('stage643_model_rank','stage643_working_rank')
z={'sequ':('en:prefix:forward:pro','en:latin-pivot:prosecutio','10536',50.62959370619177,[126,141],9),
   'flex':('en:prefix:back:re','en:latin-pivot:reflexio','4280',51.79338515417525,[129],18)}
routed={'sequ':{'overprosecute\tverb':(1038684,'prosecute + excessive over-, distinct native verb',10535),
                'prosecutable\tadj':(211718,'prosecute + -able, distinct native verb stem',10535)},
        'flex':{'prereflective\tadj':(1412642,'pre- + reflective',4286), 'semireflective\tadj':(254969,'semi- + reflective',4286),
              'reflectarray\tnoun':(704999,'reflect + array',4285),'reflectin\tnoun':(193274,'reflect + -in',4285),
              'reflectorize\tverb':(190587,'reflector + -ize',4287)}}
hold={'sequ':{
 'nonprosecution\tadj':'non- + prosecution spans exact decision not to prosecute. Formal positive base is prosecution rather than merely prosecute; no inherited separate-event proof.',
 'nonprosecution\tnoun':'non- + prosecution and failure to prosecute. Formal positive base is prosecution rather than merely prosecute; no inherited separate-event proof.',
 'overprosecute':'Exact typed overprosecute is native over- + prosecute, but frozen original has an additional separate untyped comparator. Need exact alias/whole-spelling/source scope proof; no transfer merely because names match.',
 'pursue':'Present in all six earlier arrays, already absent in both owner event snapshots. No authenticated exact whole-spelling reroute or source-bound supersession accompanies that absence.',
 'reprosecution':'Untyped archived comparator; do not identify with its typed census by spelling alone. The attached noun itself has a route via prosecution.',
 'reprosecution\tnoun':'Frozen alternatives: reprosecute + -ion OR re- + prosecution; U.S. Supreme Court certifies exactly legal repeated-trial usage, not exclusive derivation.'},
 'flex':{
 'metareflective\tadj':'Exact sense pertaining to metareflection; no proof that ancestor follows reflective instead of reflection.',
 'pseudoreflexive':'Untyped original; no matching frozen typed head/route applied in census. Ordinary reflexive ranks cannot substitute for this spelling.',
 'reflectron\tnoun':'Source explicitly reflect + -tron; conditional relation to owner reflect is supported, but exact physical semantics/owner applicability archived as undecided. No automatic membership or definitive rank redirection.',
 'reflexmate':'Untyped original; preserve separately from noun until exact whole-spelling/source role is pinned.',
 'reflexmate\tnoun':'Technical chess sense formed reflex + mate, recorded exact technical source-gap hold; owner reflex anchor is optical adjectival, not technical usage.'}}
def P(t,q,a):
 p,=c.execute('select payload from '+t+' where '+q,a).fetchone()
 return rawget(p),H(p)
def member(i):
 p,=c.execute('select b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(f'et11:membership:{i}',)).fetchone()
 return p
def score(v):return min(100,100*math.log1p(v)/math.log(301)) if v is not None else 100
def inv(v):return math.expm1(v*math.log(301)/100) if v>0 else None
targets={x.split('\t')[0] for fam in hold.values() for x in fam}
lists={}
for srcid,cp in c.execute("select id,payload from ipm_source where language='en' order by id"):
 lock=rawget(cp)['lock']; f=frequency_dir/srcid.split('/')[-1]
 assert sha(f)==lock['sha256']
 d=rawget(f.read_bytes()); x={w:[] for w in sorted(targets)}
 for rank,rec in d.items():
  for word,n in rec.items():
   if word in x:x[word].append([rank,n])
 lists[srcid]={'sha256':lock['sha256'],'matches_literal_only':x}
models={}
for fam,(oldx,newx,inc,floor,revs,N) in z.items():
 old=M+fam+':'+oldx; new=M+fam+':'+newx; result={}
 assert member(inc)==new
 ar=[]; archive0=None; invrows=[]
 for rank in ranks:
  q,qs=P(Q,'rank_table=? AND model=?',(rank,new)); r,rs=P(rank,'model=?',(new,))
  assert q['representative_F_lower']==floor and q['documented_representative']=='et11:lexeme:'+inc and not q['recorded_competitors']
  assert q['status']=='coverage_recheck_required' and not q['global_certified'] and not q['coverage_complete']
  assert len(r['documented_candidates'])==1 and r['documented_candidates'][0]['F']==[floor,floor] and r['documented_candidates'][0]['typed_frequency']
  assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
  result[rank]=dict(current_pool_sha256=qs,current_rank_sha256=rs,archived={})
  for t in A:
   a,ha=P(t,'rank_table=? AND model=?',(rank,old))
   arr=a['recorded_competitors']
   assert len(arr)==N and {x[0] for x in arr}=={'external'}
   if archive0 is None:archive0=arr
   assert archive0==arr
   result[rank]['archived'][t]=ha
   if t==A[0]:invrows.append(a['external_blocker_source_intervals'])
 assert invrows[0]==invrows[1]
 srcintervals={v['candidate']:v for v in invrows[0]}
 ev={}; hashes={}; originals={}
 rows=c.execute('select revision,payload from '+R+'_history where legacy_model=? order by revision',(old,)).fetchall()
 assert not c.execute('select payload from '+R+' where legacy_model=?',(old,)).fetchall()
 assert [i for i,p in rows]==revs
 for i,p0 in rows:
  p=rawget(p0);hashes[i]=H(p0);assert p['authority']=='user_direct_correction' and not p['comparator_arrays_copied_to_children']
  for pred in p['predecessor_owner_events']:assert hashes[pred['revision']]==pred['event_sha256']
  ev.update(p['exact_scope_routing'])
  for rank in ranks:
   a,b=p['original_rank'][rank];t=rawget(b);arr=t['recorded_competitors']
   omitted=[x for x in archive0 if x not in arr]
   assert omitted==([x for x in archive0 if x[1]=='pursue'] if fam=='sequ' else [])
   assert [x for x in archive0 if x not in omitted]==arr
   originals[str(i)+'-'+rank]={'owner_sha256':hashes[i],'old_rank_sha256':H(a),'old_pool_sha256':H(b),'archived_omission_not_implied_exclusion':omitted}
 assert all(member(i.split(':')[-1])==mo for i,mo in ev.items())
 high={x[1] for x in archive0 if x[-1]>=floor};assert high==set(hold[fam])|set(routed[fam])
 def census(ref):
  rows=c.execute("select id,payload from "+V+" where json_extract(payload,'$.reference')=?",(ref,)).fetchall()
  if not rows:return None
  (i,p),=rows; q=rawget(p)
  return dict(id=i,payload_sha256=H(p),reported_old_model=q['v181_whole_typed_model'],supplementary_slots=q['supplementary_slots'],
   slots=[{k:s[k] for k in ('source','status','glosses')} for s in q['slots']])
 lanes={}
 for x,(line,native,i) in routed[fam].items():
  a=census(x); assert a['reported_old_model']==old and not a['supplementary_slots']
  s,=a['slots'];assert s['source'][1]==line and s['status']=='documented_formation_admission_separate' and member(i)==old
  lanes[x]={'positive_formation':native,'owner_anchor':f'et11:membership:{i}','other_branch':old,'witness':a}
 left={}
 for x,v in hold[fam].items():
  hist=srcintervals.get(x)
  if hist is not None:
   i=hist['nonpoint_sources']; web=next(y[1] for k,y in i.items() if 'sorted.uk' in k); subs=[y[1] for k,y in i.items() if 'hermit' in k]
  else:
   web=None; subs=[0,0]
  # FLEX archived intervals were never blockers against the stronger old winner. Any value without exact historical role is a conditional sensitivity only.
  left[x]={'why':v,'witness':census(x),'archived_source_intervals':hist,
   'required_BNC_upper_strictly_less_IPM':inv(3*floor-score(web)-sum(map(score,subs))/2),
   'threshold_interpretation':'archived source bounds' if hist else 'conditional on substantiated zero subtitle upper bounds and unbounded web; not assigned'}
 models[new]=dict(incumbent='et11:lexeme:'+inc,F_lower=floor,predecessor=old,projections=result,all_historical_edges=archive0,owner_exact_routes=ev,owner_originals=originals,
  above_floor_different_documented_graph=lanes,remaining_exact_rank_gates=left,anonymous_comparator_count_in_checked_arrays=0)
print(json.dumps(dict(DB_writes=0,proposed_rank_changes=0,coverage_complete=False,global_certified=False,models=models,approved_ledger_diagnostic_only=lists),ensure_ascii=False,sort_keys=True,indent=2))
