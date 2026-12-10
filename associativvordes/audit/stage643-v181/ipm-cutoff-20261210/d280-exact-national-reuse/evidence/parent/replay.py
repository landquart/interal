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
roots={
 'detainer':(['detainer','detainers'],{322321,322322}),
 'detainment':(['detainment','detainments'],{195901}),
 'suspendee':(['suspendee','suspendees'],{232251}),
}
lex=J(d/'lexical.json.gz');out=[]
for m,wid,rev,child,childid in [
 ('stage643:model:ten:en:prefix:away:de',11756,126,'stage643:model:ten:en:latin-pivot:detentio',11757),
 ('stage643:model:pend:en:prefix:under:sub',8809,127,'stage643:model:pend:en:latin-pivot:suspensio',8810)
]:
 w=f'et11:lexeme:{wid}'; e,eh=get(O,'legacy_model=? AND revision=?',(m,rev))
 assert e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children']
 assert e['exact_scope_routing'][f'et11:membership:{wid}']==m and e['exact_scope_routing'][f'et11:membership:{childid}']==child
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,))
  live,held=p['recorded_competitors'],p['unbounded_or_overlapping_recorded_competitors']
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and not r['open_prior_competitors']
  inc,=[z for z in r['documented_candidates'] if z['lexeme']==w];floor=inc['F'][0];assert inc['typed_frequency'] and p['representative_F_lower']==floor
  others=[z for z in r['documented_candidates'] if z['lexeme']!=w];assert all(x['F'][1]<floor for x in others)
  ll=[[O,'legacy_model=? AND revision=?',[m,rev],eh]]
  original=json.loads(e['original_rank'][t][1])['recorded_competitors']; orig0=None
  for tb in tabs:
   z,zh=get(tb,qs,(t,m));assert z['recorded_competitors']==original;ll.append([tb,qs,[t,m],zh])
   if orig0 is None:orig0={x['candidate']:x['nonpoint_sources'] for x in z['external_blocker_source_intervals']}
  priced={}; reusable={}
  for ref in sorted({z[1] for z in original if z[-1]>=floor}):
   if ref.split('\t')[0]=='colposuspension':
    d0,dh=get('stage643_exact_national_recorded_rosters_d277',qs,(t,child));ll.append(['stage643_exact_national_recorded_rosters_d277',qs,[t,child],dh])
    oo=d0['proof'];assert oo['full_original_roster']==sorted(original)
    cap=float(oo['range_proofs'][ref]['arithmetic']['F'])
    reusable[ref]=cap
    continue
   word=ref.split('\t')[0]; forms,loci=roots[word]
   z=[x for x in lex if x['word']==word]; assert {x['line'] for x in z}==loci
   where="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?"
   k='et11:family:'+m.split(':')[2]
   ce,h=get(C,where,(k,ref));ll.append([C,where,[k,ref],h])
   assert ce['source_articles']==len(z) and not ce['supplementary_slots']
   expected={(q0['line'],i,q0['sha256'],s['id']) for q0 in z for i,s in enumerate(q0['senses'])}
   assert expected=={tuple(x['source'][1:]) for x in ce['slots']}
   b0,w0,s0,de=pp(forms); h0=orig0[ref];for_sub=[D(str(h0[kx][1] or 0)) for kx in (s16,s18)]
   cap=ceil((cat(b0)+cat(w0)+cat((sum(s0)+sum(for_sub))/2))/3)
   priced[ref]=dict(**de,F_upper=cap,native_sources=ce['slots'],literal_forms=forms,source_upper={B:str(b0),W:str(w0)},full_archived_historical_source_slots_preserved=True)
  caps={x:z['F_upper'] for x,z in priced.items()}|reusable
  new=[z[:3]+[caps[z[1]]] if z in held else z for z in live]
  mx=max([*caps.values(),*[z[-1] for z in original if z[1] not in caps],*[x['F'][1] for x in others]])
  out.append(dict(rank_table=t,model=m,winner=w,F=inc['F'],live_rank_sha256=rh,live_q_sha256=ph,
       live_edges=live,held_edges=held,new_edges=new,archive_locks=ll,recorded_only=True,coverage_complete=False,
       global_certified=False,maximum_possible_F=mx,proof=dict(source_locks=source,source_rows=priced,
           exact_reuse_from_child=reusable,original_full_roster=original)))
print(json.dumps(dict(records=out,recorded_only=True),sort_keys=True,ensure_ascii=False,indent=2))
