"""Read-only exact EN one-cut national rank proofs; preserve physical positive envelopes."""
import sqlite3,json,hashlib,sys,unicodedata,decimal,gzip
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D=sha(src) # Apply pins the parent physical and logical SHA against the verified receipt.
assert sha(src)==D
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc'); L=read('dict'); U=read('uk')
lexrows={}
for h in L:lexrows[h['line']]=h
r,=c.execute("select payload from ipm_source where id=?",('en/bnc-clean2.lemmatized_spacy_ipm6.json',)).fetchone()
assert sha(app)==json.loads(r)['lock']['sha256']
app0=[(w,decimal.Decimal(str(v))) for i in json.loads(app.read_bytes()).values() for w,v in i.items()]
D0=decimal.Decimal; decimal.getcontext().prec=55
def up(x):return x.quantize(D0('.000000000001'),rounding=decimal.ROUND_CEILING)
def cat(x):return min(100,up(100*(1+x).ln()/D0(301).ln()))
R=('stage643_model_rank','stage643_working_rank')
A=('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')
Q='current_recorded_pool'
M='stage643:model:'
SEC=M+'sec:en:latin-pivot:dissectio'; SS=M+'solu:en:latin-pivot:solubilis'; VIV=M+'viv:en:latin-pivot:uiuidus'
models={SEC:('dissection',10394,13.556005231165042,[(M+'sec:en:prefix:apart:dis',130)]),
 SS:('soluble',10820,17.58468881069076,[(SS,None),(M+'solu:en:prefix:negative:in',154)])}
data={
 'microdissection\tnoun':(275912,1,'From micro- + dissection.','microdissection','microdissect',['micro'],['dissection','dissections']),
 'insolubly\tadv':(179882,1,'From insoluble + -ly.','insolubly-wide','insolubl',[],[]),
 'nonsoluble\tadj':(321827,1,'From non- + soluble.','nonsoluble','nonsolubl',['non'],['soluble'])}
def caps(ref,src):
 line,count,et,bk,bs,pp,qq=data[ref]
 title=ref.split('\t')[0]
 bh=B[bk]; bc=bh['raw_shell_count']; co=bh['cooccurrence_upper_token_count'] if pp else 0
 pad=sum(v for t,v in app0 if bs in n(t))
 assert bc+co>0
 b0=up(D0(bc+co)*10**6/95796123+pad)
 def countuk(xs):
  return [sum(U['targets'][q][k] for q in xs) for k in ('raw_count','approved_count')]
 ukkey='insolubly' if title=='insolubly' else bs
 uf=countuk([ukkey])
 pu=countuk(pp);qu=countuk(qq)
 choose=min((pu,qu),key=sum)
 ur,ua=[x+y for x,y in zip(uf,choose)]
 dedup=None
 if title=='nonsoluble':
  # Same edition fixed D256 normalization, not fitted to this target. It
  # proves every approved solitary soluble occurrence already covered by
  # same-edition original surface envelope. Retain all other raw rows.
  assert choose==qu and pp==['non'] and qq==['soluble']
  d0=U['targets']['soluble']
  fixed=lambda w:w.strip().casefold().strip(chr(39)+chr(34)+'.')
  subset=[r for r in d0['raw_exact'] if fixed(r[1])=='soluble']
  assert d0['approved_exact']==[['soluble',4933]] and sum(r[2] for r in subset)==4933 and d0['raw_count']==4943
  dedup=dict(fixed_transform='strip -> casefold -> strip ASCII quotes and dot',exact_same_edition_raw_rows=subset,approved_display_rows=d0['approved_exact'],discarded_duplicate_not_original_count=4933)
  ua-=4933
 u0=up(D0(ua+ur)*10**6/1774340186) if ur else None
 assert len(src)==2 and all(u is not None and le==0 for le,u in src.values())
 ss=sum(D0(str(v[1])) for v in src.values())/2
 f=up((cat(b0)+(cat(u0) if u0 is not None else 100)+cat(ss))/3)
 return dict(F=str(f),BNC_joined_native=bc,BNC_native_split_document_length_bound=co,BNC_approved_pad=str(pad),
  UK_exact_joined_native_and_padded=uf,UK_split_sides=[pu,qu],UK_chosen_split=choose,UK_same_source_overlap_proof=dedup,
  archived_Sub_IPM_source_bounds=src,BNC_IPM=str(b0),UK_IPM=None if u0 is None else str(u0),
  required_UK_IPM_to_close_if_still_unverified=None)
def census(ref):
 mode=ref.split('\t'); line,ns,et,*_=data[ref]
 z=lexrows[line]; assert [z['word'],z['pos']]==mode and len(z['senses'])==ns and et in z['etymology_text']
 schema='stage643_v181_reconciled_census'
 k,raw=c.execute(f"select id,payload from {schema} where json_extract(payload,'$.reference')=?", (ref,)).fetchone()
 v=json.loads(raw); assert len(v['slots'])==ns and not v['supplementary_slots']
 for i,(a,s) in enumerate(zip(v['slots'],z['senses'],strict=True)):
  assert a['source'][1:]==[line,i,z['sha256'],s['id']] and a['glosses']==s['glosses'] and a['status']=='documented_formation_admission_separate'
 return dict(census_key=k,census_SHA=H(raw),all_exact_slots=v['slots'],formative=et,raw_article=line,raw_SHA=z['sha256'],forms=z['forms'],senses=[(i,x['id'],x['glosses']) for i,x in enumerate(z['senses'])])
out={}
for m,(ww,mid,floor,ancestors) in models.items():
 rs={}
 pins=[]
 for rt in R:
  z,zh=get(rt.removeprefix('stage643_'),'model=?',(m,));l,lh=get(Q,'rank_table=? AND model=?',(rt,m))
  lex=f'et11:lexeme:{mid}'; assert z['documented_representative']==lex and next(q for q in z['documented_candidates'] if q['lexeme']==lex)=={'F':[floor,floor],'lexeme':lex,'typed_frequency':True,'word':ww}
  assert l['representative_F_lower']==floor and l['status']=='coverage_recheck_required' and not l['coverage_complete'] and not l['global_certified']
  assert not z['open_prior_competitors'] and not z['open_internal_competitors'] and all(q['F'][1]<floor for q in z['documented_candidates'] if q['lexeme']!=lex)
  source={};allold=[];ahh={}
  for old,rev in ancestors:
   ae=None
   if rev:
    ev,eh=get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,rev)); assert ev['authority']=='user_direct_correction'
    k,= [q for q,v in ev['exact_scope_routing'].items() if v==m]
    assert k==f'et11:membership:{mid if m==SEC else 10828}'
    a,b=ev['original_rank'][rt];ae=json.loads(b)['recorded_competitors']
    pins.append((old,rev,eh,H(a),H(b)))
   hx={}
   for t in A:
    a,ah=get(t+'_disposition','rank_table=? AND model=?',(rt,old));hx[t]=ah
    rr=a['recorded_competitors']
    assert len(rr)==1 and (ae is None or rr==ae)
    if t==A[0]:
     ae=rr
     x,=a['external_blocker_source_intervals']; assert x['candidate']==rr[0][1]
     source[rr[0][1]]={k:v for k,v in x['nonpoint_sources'].items() if 'hermit_' in k}
   allold.extend(ae);ahh[old]=hx
  assert len(allold)==len(l['recorded_competitors']) and sorted(allold)==sorted(l['recorded_competitors'])
  comparisons={}
  for _,ref,_,cf in allold:
   cen=census(ref);assert all(x['model']==m for x in cen['all_exact_slots'])
   n0=caps(ref,source[ref]); n0['required_UK_IPM_to_close_if_still_unverified']=str(up(((3*D0(str(floor))-cat(D0(n0['BNC_IPM']))-cat(sum(D0(str(j[1])) for j in source[ref].values())/2))*D0(301).ln()/100).exp()-1))
   comparisons[ref]=dict(census=cen,arithmetic=n0)
  rs[rt]=dict(archive=ahh,full_original_roster=sorted(allold),live=[zh,lh],strict=all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in [*comparisons.values()]),range_proofs=comparisons)
 out[m]=dict(scoped_incumbent=mid,floor=floor,owner_pins=pins,ranks=rs)
block={}
for rt in R:
 z,zh=get(rt.removeprefix('stage643_'),'model=?',(VIV,)); l,lh=get(Q,'rank_table=? AND model=?',(rt,VIV));ww,=z['documented_candidates']
 assert ww['lexeme']=='et11:lexeme:12604' and ww['typed_frequency'] and ww['F']==[12.118032996453715,34.41508909102585]
 a,q=l['recorded_competitors'];assert q==['external','vividly\tadv',21.209474079876426,21.209474079876426]
 main,=c.execute('select payload from membership where id=?',('et11:membership:12604',)).fetchone()
 assert json.loads(main)['gloss']=='Full of life; strikingly alive.'
 ipm,=c.execute('select payload from ipm_lexeme where id=?',(ww['lexeme'],)).fetchone(); x=json.loads(ipm)
 v=lexrows[78024]; assert 'From vivid + -ly.' in v['etymology_text']
 block[rt]=dict(incumbent=ww['F'],rank_SHA=zh,pool_SHA=lh,incumbent_interval_SHA=H(ipm),exact_scope_SHA=H(main),vividly_observed_existing_upper=q[-1],
                 vividly_direct_same_model=[78024,v['sha256'],v['etymology_text']],remaining_live_roster=l['recorded_competitors'],
                 required_additional_UK_lexical_IPM_if_BNC_floor_and_subtitles_unchanged=str(up(((3*D0(str(q[-1]))-D0(str(x['categories']['normative']['F'][0])))*D0(301).ln()/100).exp()-1)),closed=False)
print(json.dumps(dict(schema='interal-d282-english-sec-solu-and-viv-gate/1',source_sqlite_sha256=D,source_extracts={k:hashlib.sha256(gzip.decompress((p/(k+'.json.gz')).read_bytes())).hexdigest() for k in ('bnc','uk','dict')},models=out,precise_VIV_gate=block,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
