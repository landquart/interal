"""Read-only exact EN one-cut national rank proofs; preserve physical positive envelopes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='7a545cf7e1eff72088e67d2ed777db3f18119c620f3faed91964fd2d23872fad'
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
RAW=[
 ('fac:en:latin-pivot:praefectus','fac:en:prefix:before:prae',161,1147,'prefect',16.82362229920678,
  'subprefect\tnoun',452458,2,'From sub- + prefect.','subprefect','subprefect',('subprefect','prefect','prefects')),
 ('numer:en:latin-pivot:numerabilis','numer:en:prefix:negative:in',155,8308,'innumerable',17.025430444230377,
  'innumerably\tadv',194902,1,'From innumerable + -ly.','innumerabl','innumerably',('innumerably',))]
out={}
for model,old,rev,mid,ww,floor,ref,line,ns,et,bs,bk,uk in RAW:
 m,o=M+model,M+old
 ev,eh=get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(o,rev))
 assert ev['authority']=='user_direct_correction' and ev['exact_scope_routing']=={f'et11:membership:{mid}':m}
 lex,sense,b,r=c.execute('select m.lexeme_id,m.sense_id,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.id=?',(f'et11:membership:{mid}',)).fetchone()
 assert lex==f'et11:lexeme:{mid}' and b==m and json.loads(r)['word']==ww
 w,pos=ref.split('\t'); native=lexrows[line]
 assert native['word']==w and native['pos']==pos and len(native['senses'])==ns and et in native['etymology_text']
 ck,pay=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?", (ref,)).fetchone()
 sv=json.loads(pay); assert len(sv['slots'])==ns and not sv['supplementary_slots']
 for i,(a,s) in enumerate(zip(sv['slots'],native['senses'],strict=True)):
  assert a['source'][1:]==[line,i,native['sha256'],s['id']] and a['glosses']==s['glosses'] and a['model']==m and a['status']=='documented_formation_admission_separate'
 rs={}
 for rt in R:
  z,zh=get(rt.removeprefix('stage643_'),'model=?',(m,));l,lh=get(Q,'rank_table=? AND model=?',(rt,m)); l0=c.execute('SELECT payload FROM stage643_'+Q+' WHERE rank_table=? AND model=?',(rt,o)).fetchone()
  assert z['documented_representative']==lex and z['documented_candidates']==[{'F':[floor,floor],'lexeme':lex,'typed_frequency':True,'word':ww}]
  assert not l0 and l['representative_F_lower']==floor and l['status']=='coverage_recheck_required' and not l['coverage_complete'] and not l['global_certified']
  assert not z['open_prior_competitors'] and not z['open_internal_competitors']
  ae,be=ev['original_rank'][rt];rr0=json.loads(be)['recorded_competitors'];assert len(rr0)==1 and rr0[0][1]==ref and l['recorded_competitors']==rr0
  hx={}
  for n0 in A:
   a,ah=get(n0+'_disposition','rank_table=? AND model=?',(rt,o));hx[n0]=ah;assert a['recorded_competitors']==rr0
   if n0==A[0]:
    x,=a['external_blocker_source_intervals']; assert x['candidate']==ref
    S={k:v for k,v in x['nonpoint_sources'].items() if 'hermit_' in k}
  assert len(S)==2 and all(u is not None and le==0 for le,u in S.values())
  ss=sum(D0(str(v[1])) for v in S.values())/2
  bn=B[bk]; bc=bn['raw_shell_count']; co=bn['cooccurrence_upper_token_count'] if w=='subprefect' else 0
  pad=sum(v for t,v in app0 if bs in n(t))
  assert bc+co>0
  b0=up(D0(bc+co)*10**6/95796123+pad)
  ua=sum(U['targets'][q]['approved_count'] for q in uk);ur=sum(U['targets'][q]['raw_count'] for q in uk)
  u0=up(D0(ua+ur)*10**6/1774340186) if ur else None
  f=up((cat(b0)+(cat(u0) if u0 is not None else 100)+cat(ss))/3)
  rs[rt]=dict(archive= hx,owner_original_SHA=[H(ae),H(be)],full_original_roster=rr0,live=[zh,lh],strict= f<D0(str(floor)),
     range_proofs={ref:dict(arithmetic=dict(F=str(f),BNC_joined_native=bc,BNC_native_split_document_length_bound=co,BNC_approved_pad=str(pad),
      UK_joined_and_split_positive_native=ur,UK_approved_pad=ua,UK_joins_or_shell=uk,archived_Sub_IPM_source_bounds=S,BNC_IPM=str(b0),UK_IPM=None if u0 is None else str(u0),
      required_UK_IPM_to_close_if_still_unverified=str(up(((3*D0(str(floor))-cat(b0)-cat(ss))*D0(301).ln()/100).exp()-1))), census=dict(key=ck,SHA=H(pay),all_exact_slots=sv['slots'],formation=et,raw_article=line,raw_SHA=native['sha256'],forms=native['forms'],senses=[(i,x['id'],x['glosses']) for i,x in enumerate(native['senses'])]))})
 out[m]=dict(scoped_incumbent=mid,floor=floor,owner_pins=[(rev,eh)],owner_member_SHA=H(r),ranks=rs)
print(json.dumps(dict(schema='interal-d280-english-two-one-cut-recorded-rosters/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','uk','dict')},models=out,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
