"""Conservative source envelopes for the simultaneous exact English historical rosters."""
from pathlib import Path
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
src,d,ba=map(Path,sys.argv[1:]); c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(gzip.decompress(p.read_bytes())) if p.suffix=='.gz' else json.loads(p.read_bytes())
def H(x):return hashlib.sha256(x).hexdigest()
def get(t,w,args):
 value,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(value),H(value.encode())
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
s16='en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json';s18='en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
source=dict(c.execute('select id,sha256 from ipm_source where id in (?,?,?,?)',(B,W,s16,s18)))
assert H(ba.read_bytes())==source[B]=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
assert source[W]=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
approved=[(w,norm(w),v) for obj in J(ba).values() for w,v in obj.items()]
sub=J(d/'subtitles.json.gz')
assert source[s16]==sub['2016']['approved_sha'] and source[s18]==sub['2018']['approved_sha']
bj,wj=[J(d/(x+'.json.gz')) for x in ('bnc','uk')]
assert bj['rows']==13183627 and wj['rows']==10938989 and wj['mass']==2128165157
br,wr=[x['targets'] for x in (bj,wj)]
Q='stage643_current_recorded_pool'; C='stage643_v181_reconciled_census'; O='stage643_owner_postroot_batch_model_split_history'; qs='rank_table=? AND model=?'
tabs=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
def up(n,den):return (D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING)
def ceil(x):return float(x.quantize(D('.000000001'),rounding=ROUND_CEILING))
def cat(x):return min(D(100),D(100)*(1+x).ln()/D(301).ln())
def pp(forms):
 cb={}; cw={}; pw={}; adj={}
 for f in forms:
  b,w=br[f],wr[f];cuts=[[f[:i],f[i:]] for i in range(1,len(f))]
  assert cuts==[x[:2] for x in b['joins']]==[x[:2] for x in w['joins']]
  for _,_,u,l in b['joins']:assert u==sum(min(x,y) for _,x,y in l)
  for a,n in b['joined'].items(): assert a not in cb or cb[a]==n; cb[a]=n
  for x in w['joined_raw']: assert x[0] not in cw or cw[x[0]]==x; cw[x[0]]=x
  for x in w['joined_approved']: assert x[0] not in pw or pw[x[0]]==x; pw[x[0]]=x
  adj[f]={'bnc':sum(x[2] for x in b['joins']),'uk':sum(min(g+e,k+q) for _,_,g,k,e,q in w['joins'])}
 nb=sum(cb.values())+sum(x['bnc'] for x in adj.values())
 nw=sum(x[2] for x in cw.values())+sum(x[2] for x in pw.values())+sum(x['uk'] for x in adj.values())
 old=[(w,v) for w,k,v in approved if any(f in k for f in forms)]
 sci=[sum(D(sub[y]['targets'][f]['upper_IPM']) for f in forms) for y in ('2016','2018')]
 bp=up(nb,95796123)+sum(D(str(x[1])) for x in old);wp=up(nw,1774340186)
 return bp,wp,sci,dict(whole_and_split_envelopes={'bnc_counts':nb,'uk_counts':nw,'duplicate_physical_and_approved_padding':True,'joins':adj},bnc_approved_extra=old,UK_exact_row_ids={'raw':sorted(cw),'approved':sorted(pw)})
Q='stage643_current_recorded_pool'; C='stage643_v181_reconciled_census'; O='stage643_owner_postroot_batch_model_split_history'; qs='rank_table=? AND model=?'
tabs=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
def up(n,den):return (D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING)
def ceil(x):return float(x.quantize(D('.000000001'),rounding=ROUND_CEILING))
def cat(x):return min(D(100),D(100)*(1+x).ln()/D(301).ln())
def pp(forms):
 cb={}; cw={}; pw={}; adj={}
 for f in forms:
  b,w=br[f],wr[f];cuts=[[f[:i],f[i:]] for i in range(1,len(f))]
  assert cuts==[x[:2] for x in b['joins']]==[x[:2] for x in w['joins']]
  for _,_,u,l in b['joins']:assert u==sum(min(x,y) for _,x,y in l)
  for a,n in b['joined'].items(): assert a not in cb or cb[a]==n; cb[a]=n
  for x in w['joined_raw']: assert x[0] not in cw or cw[x[0]]==x; cw[x[0]]=x
  for x in w['joined_approved']: assert x[0] not in pw or pw[x[0]]==x; pw[x[0]]=x
  adj[f]={'bnc':sum(x[2] for x in b['joins']),'uk':sum(min(g+e,k+q) for _,_,g,k,e,q in w['joins'])}
 nb=sum(cb.values())+sum(x['bnc'] for x in adj.values())
 nw=sum(x[2] for x in cw.values())+sum(x[2] for x in pw.values())+sum(x['uk'] for x in adj.values())
 old=[(w,v) for w,k,v in approved if any(f in k for f in forms)]
 sci=[sum(D(sub[y]['targets'][f]['upper_IPM']) for f in forms) for y in ('2016','2018')]
 bp=up(nb,95796123)+sum(D(str(x[1])) for x in old);wp=up(nw,1774340186)
 return bp,wp,sci,dict(whole_and_split_envelopes={'bnc_counts':nb,'uk_counts':nw,'duplicate_physical_and_approved_padding':True,'joins':adj},bnc_approved_extra=old,UK_exact_row_ids={'raw':sorted(cw),'approved':sorted(pw)})
m='stage643:model:mov:en:latin-pivot:commotio';old='stage643:model:mov:en:prefix:together:con';ref='commotional\tadj'
w='et11:lexeme:728'
e,eh=get(O,'legacy_model=? AND revision=?',(old,155))
assert e['authority']=='user_direct_correction' and e['exact_scope_routing']=={'et11:membership:728':m} and not e['comparator_arrays_copied_to_children']
z,=[x for x in J(d/'lexical.json.gz') if x['word']=='commotional']
assert z['pos']=='adj' and z['etymology_text'].splitlines()[-1]=='From commotion + -al.' and all(set(x['tags'])&{'comparative','superlative'} for x in z['forms'])
wh="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:mov' AND json_extract(payload,'$.reference')=?"
ce,ch=get(C,wh,(ref,));assert ce['source_articles']==1 and not ce['supplementary_slots']
for i,(l,r) in enumerate(zip(ce['slots'],z['senses'],strict=True)):
 assert l['source'][1:]==[321884,i,z['sha256'],r['id']] and l['glosses']==r['glosses'] and l['model']==m and not l['holds']
bu,wu,ss,detail=pp(['commotional']); dedup=J(d/'sub-commotion-map.json')
dept={}
for y,den in [('2016',534751689),('2018',690871569)]:
 z0=dedup[y]; zz=z0['targets']['commotion'];native=sub[y]
 assert z0['denominator']==native['denominator']==den and z0['original_raw_sha']==native['raw_sha'] and z0['approved_sha']==native['approved_sha']
 assert zz['rounded_match_approved'] and round(sum(x[2] for x in zz['contributors'])*1000000/den,6)==zz['approved_ipm']
 [left,right,x,y0,a,b]=next(q for q in native['targets']['commotional']['splits'] if q[:2]==['commotion','al'])
 n0=zz['literal_overlap'];assert (n0==sum(x[2] for x in zz['contributors'] if x[1]=='commotion') and 0<n0<=min(x,a) and x+a<=y0+b)
 # Remove only verified physical overlap in the ONE shared commotion constituent.
 v=(D(n0)*1000000/den).quantize(D('.000001'),rounding='ROUND_FLOOR');dept[y]=dict(overlapping_tokens=n0,subtract_IPM_lower=str(v),old_broad_IPM=str(native['targets']['commotional']['upper_IPM']))
sv=(sum(ss)-sum(D(u['subtract_IPM_lower']) for u in dept.values()))/2
out=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,));live=p['recorded_competitors'];held=p['unbounded_or_overlapping_recorded_competitors']
 inc,=r['documented_candidates'];floor=inc['F'][0];assert inc['lexeme']==w and inc['typed_frequency'] and p['status']=='coverage_recheck_required' and not p['coverage_complete']
 assert not r['open_prior_competitors'] and not r['open_internal_competitors']
 orig=json.loads(e['original_rank'][t][1])['recorded_competitors']
 assert orig==live==held==[['external',ref,66.66666666666667,66.66666666666667]]
 ll=[[O,'legacy_model=? AND revision=?',[old,155],eh],[C,wh,[ref],ch]]
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tb='stage643_'+a+'_disposition'
  ar,ah=get(tb,qs,(t,old));assert ar['recorded_competitors']==orig+[['prior:archive_open','et11:membership:751',11.731675930565679,11.731675930565679]];ll.append([tb,qs,[t,old],ah])
  if a=='original_cap_model':
   zz,=ar['external_blocker_source_intervals'];assert zz['candidate']==ref and zz['nonpoint_sources'][s16]==zz['nonpoint_sources'][s18]==[0,0.0]
 f=max(11.731675930565679,ceil((cat(bu)+cat(wu)+cat(sv))/3))
 assert f<floor,(f,floor)
 out.append(dict(rank_table=t,model=m,winner=w,F=inc['F'],live_rank_sha256=rh,live_q_sha256=ph,
      maximum_possible_F=f,live_edges=live,held_edges=held,new_edges=[live[0][:3]+[f]],archive_locks=ll,
      recorded_only=True,coverage_complete=False,global_certified=False,proof=dict(source_excerpt=ce['slots'],source_IPM_upper={B:str(bu),W:str(wu),'HeRMIT_mean':str(sv)},duplicate_source_rows_demonstrated=dept,other_joins_still_fully_padded=True,details=detail)))
print(json.dumps(dict(records=out,recorded_only=True),sort_keys=True,ensure_ascii=False,indent=2))
