"""Conservative source envelopes for all 7 interfering recorded SON/-ic surfaces."""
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
sub=J(d/'subtitles-son.json.gz')
assert source[s16]==sub['2016']['approved_sha'] and source[s18]==sub['2018']['approved_sha']
bj,wj=[J(d/(x+'.json.gz')) for x in ('bnc-split','uk-split')]
bx,wx=[J(d/(x+'.json.gz')) for x in ('extra-bnc','extra-uk')]
assert bj['rows']==bx['rows']==13183627 and wj['rows']==wx['rows']==10938989 and wj['mass']==wx['mass']==2128165157
br,wr=[{**a['targets'],**b['targets']} for a,b in [(bj,bx),(wj,wx)]]
opts={
 'infrasonic\tadj':(102232,2,['infrasonic']),
 'magnetosonic\tadj':(265599,1,['magnetosonic']),
 'plasmasonic\tadj':(368396,2,['plasmasonic']),
 'sonicate\tverb':(201904,1,['sonicate','sonicates','sonicated','sonicating']),
 'sonication\tnoun':(201911,1,['sonication','sonications']),
 'stereosonic\tadj':(1276387,1,['stereosonic']),
 'transonic\tadj':(58680,3,['transonic','transsonic'])
}
m='stage643:model:son:en:native-suffix:relational:-ic'; floor=30.638833674859256
C='stage643_v181_reconciled_census'; Q='stage643_current_recorded_pool'
qs='rank_table=? AND model=?'
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
pluck={z['line']:z for z in J(d/'lexical.json.gz')}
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
out=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,))
 live,held=p['recorded_competitors'],p['unbounded_or_overlapping_recorded_competitors']
 assert p['representative_F_lower']==floor and p['status']=='recorded_competitor_not_strictly_bounded' and len(live)==12 and {z[1] for z in held}==set(opts)
 assert not any(r[k] for k in ('open_prior_competitors','open_internal_competitors'))
 inc,=r['documented_candidates']; assert inc['lexeme']=='et11:lexeme:10888' and inc['typed_frequency'] and inc['F']==[floor,floor]
 locks=[]; a0=None
 for tab in A:
  ar,ah=get(tab,qs,(t,m));locks.append([tab,qs,[t,m],ah])
  assert [x[:3] for x in ar['recorded_competitors']]==[x[:3] for x in live]
  if a0 is None:a0={x['candidate']:x['nonpoint_sources'] for x in ar['external_blocker_source_intervals']}
 vals={}; details={}
 for ref,(i,n,forms) in opts.items():
  wh="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:son' AND json_extract(payload,'$.reference')=?"
  ce,h=get(C,wh,(ref,));locks.append([C,wh,[ref],h])
  z=pluck[i];assert z['word']==ref.split('\t')[0] and len(z['senses'])==len(ce['slots'])==n and not ce['supplementary_slots']
  fs={norm(x['form']) for x in (z['forms'] or ()) if 'comparative' not in x['tags'] and 'superlative' not in x['tags']}
  assert set(forms)=={z['word']}|fs
  for ix,(so,nn) in enumerate(zip(ce['slots'],z['senses'])):
   assert so['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',i,ix,z['sha256'],nn.get('id')] and so['glosses']==nn['glosses']
  b,w,s,detail=pp(forms); locks0=a0[ref]
  s=[s[i]+D(str(locks0[k][1])) for i,k in enumerate((s16,s18))]
  v=ceil((cat(b)+cat(w)+cat(sum(s)/2))/3);assert v<floor,(ref,v,b,w,s)
  vals[ref]=v;details[ref]=dict(**detail,F_upper=v,source_IPM_caps={B:str(b),W:str(w),s16:str(s[0]),s18:str(s[1])},
      archived=locks0,native_sources=ce['slots'],full_frozen_head=z['sha256'],all_lexical_forms=forms)
 new=[z[:3]+[vals[z[1]]] if z[1] in vals else z for z in live]
 mx=max(z[-1] for z in new);assert mx<floor
 out.append(dict(rank_table=t,model=m,winner=inc['lexeme'],F=inc['F'],live_rank_sha256=rh,live_q_sha256=ph,
     live_edges=live,held_edges=held,new_edges=new,archive_locks=locks,recorded_only=True,coverage_complete=False,
     global_certified=False,maximum_possible_F=mx,proof=dict(source_locks=source,exact_candidate_upper_bounds=details,
         prior_already_bounded_edges=[z for z in live if z[1] not in opts],no_point_frequency_or_admission_changes=True)))
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
