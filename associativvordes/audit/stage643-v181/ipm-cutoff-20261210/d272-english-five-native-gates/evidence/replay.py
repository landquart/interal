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
sub,subx=[J(d/(x+'.json.gz')) for x in ('subtitles','extra-subtitles')]
for y in sub:
 assert sub[y]['full_mass']==subx[y]['full_mass'] and sub[y]['full_rows']==subx[y]['full_rows'] and sub[y]['approved_sha']==subx[y]['approved_sha']
 sub[y]['targets'].update(subx[y]['targets'])
assert source[s16]==sub['2016']['approved_sha'] and source[s18]==sub['2018']['approved_sha']
bj,wj=[J(d/(x+'.json.gz')) for x in ('bnc','uk')]
bx,wx=[J(d/(x+'.json.gz')) for x in ('extra-bnc','extra-uk')]
assert bj['rows']==bx['rows']==13183627 and wj['rows']==wx['rows']==10938989 and wj['mass']==wx['mass']==2128165157
br,wr=[{**a['targets'],**b['targets']} for a,b in [(bj,bx),(wj,wx)]]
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
opts={
'tend:en:prefix:direction:in':('tend:en:prefix:direction:in',11848,[129,149,165]),
'tend:en:prefix:direction:ad':('tend:en:prefix:direction:ad',11852,[147]),
'tribu:en:prefix:together:con':('tribu:en:prefix:together:con',12233,[127]),
'volu:en:latin-pivot:revolutio':('volu:en:prefix:back:re',12807,[148]),
'trah:en:latin-pivot:attractivus':('trah:en:prefix:direction:ad',12151,[149]),
}
extra={
'counterintention':['counterintentions'],'laborintensiveness':['labourintensiveness'],
'crossattention':['crossattentions'],'metaattention':['metaattentions'],
'fecalrevolution':['faecalrevolution','fecalrevolutions','faecalrevolutions']
}
natives=J(d/'lexical.json.gz')+J(d/'extra-lexical.json.gz')
known={}
for z in natives:
 known.setdefault(norm(z['word']),[]).append(z)
def cap(ref,arch,k,locks):
 root=norm(ref.split('\t')[0]); heads=known[root]
 forms=sorted({root,*extra.get(root,[]),*(norm(f['form']) for z in heads for f in (z['forms'] or ()) if not set(f['tags'])&{'comparative','superlative'})})
 assert all(f in br and f in wr and all(f in sub[s]['targets'] for s in sub) for f in forms),(ref,forms)
 for z in heads:
  assert z['senses'] and z['sha256']
  cond="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?"
  scope=(f'et11:family:{k}',z['word']+'\t'+z['pos'])
  v=c.execute('select payload from '+C+' where '+cond,scope).fetchone()
  if v is not None:
   a,sha=get(C,cond,scope);locks[C,cond,tuple(scope)]=sha
   assert all(x['source'][1]==z['line'] and x['source'][3]==z['sha256'] for x in a['slots']),scope
 b,w,s,de=pp(forms)
 s=[s[i]+D(str(arch.get(u,[0,0])[1] or 0)) for i,u in enumerate((s16,s18))]
 f=ceil((cat(b)+cat(w)+cat(sum(s)/2))/3)
 return dict(**de,F_upper=f,all_forms_charged=forms,old_source_intervals=arch,source_ipm_upper={B:str(b),W:str(w),s16:str(s[0]),s18:str(s[1])},
     native_articles=[dict(head=z['word'],pos=z['pos'],line=z['line'],sha=z['sha256'],senses=len(z['senses'])) for z in heads])
model=lambda m:'stage643:model:'+m
rows=[]
for ss,(oo,wid,revs) in opts.items():
 m,old=model(ss),model(oo);k=ss.split(':')[0];w=f'et11:lexeme:{wid}'
 v0={}
 for rev in revs:
  a,h=get(O,'legacy_model=? AND revision=?',(old,rev))
  assert a['authority']=='user_direct_correction' and a['no_historical_membership_or_frequency_mutation'] and not a['comparator_arrays_copied_to_children']
  for ek in a['predecessor_owner_events']:
   if ek['revision'] in v0:assert ek['event_sha256']==v0[ek['revision']][1]
  v0[rev]=(a,h)
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,));live=p['recorded_competitors']; held=p['unbounded_or_overlapping_recorded_competitors']
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck']
  assert not r['open_prior_competitors'] and not r['open_internal_competitors']
  inc,=[z for z in r['documented_candidates'] if z['lexeme']==w];floor=inc['F'][0];assert inc['typed_frequency'] and p['representative_F_lower']==floor
  others=[z for z in r['documented_candidates'] if z['lexeme']!=w];assert all(x['F'][1]<floor for x in others)
  locks={(O,'legacy_model=? AND revision=?',(old,n)):v1[1] for n,v1 in v0.items()}
  rosters=[]; historical_intervals={}
  for tab in tabs:
   a,ah=get(tab,qs,(t,old));locks[(tab,qs,(t,old))]=ah;rosters.extend(a['recorded_competitors'])
   if tab==tabs[0]:historical_intervals={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
  for a,h in v0.values():rosters.extend(json.loads(a['original_rank'][t][1])['recorded_competitors'])
  if old!=m:
   a,ah=get(Q,qs,(t,old));locks[(Q,qs,(t,old))]=ah;rosters.extend(a['recorded_competitors'])
  keys={tuple(z) for z in [*live,*rosters]}
  # Price every recorded or ancestral above-floor literal, including bare and alternate POS.
  # This is deliberately stronger than relying on these records' current model membership.
  assert all(z[0]=='external' for z in keys if z[-1]>=floor)
  priced={ref:cap(ref,historical_intervals.get(ref,{}),k,locks) for ref in sorted({z[1] for z in keys if z[-1]>=floor})}
  contrasts={}
  if ss=='trah:en:latin-pivot:attractivus':
   cc='1de51c920787b84b0f438f08d320dd33b4a28f70d1ec20fc95e034a57da47a9b'
   ar,ah=get(C,'id=?',(cc,));locks[(C,'id=?',(cc,))]=ah
   slot,=ar['slots'];ah0,=[z for z in known['attractable'] if z['pos']=='adj']
   assert ar['reference']=='attractable\tadj' and not ar['supplementary_slots'] and len(ah0['senses'])==1
   assert slot['source'][1:]==[ah0['line'],0,ah0['sha256'],ah0['senses'][0]['id']]
   assert slot['model']==old and slot['status']=='documented_formation_admission_separate' and 'From attract + -able.' in ah0['etymology_text']
   assert not any(z[1]==ar['reference'] for z in live)
   contrasts[ar['reference']]=dict(record_sha=ah,exact_source=slot['source'],route='attract + -able; distinct from attractive/attractivus',numeric_bound_retained=priced[ar['reference']]['F_upper'])
  old_caps=[x[-1] for x in keys if x[-1]<floor]
  maximum=max([0,*old_caps,*[z['F'][1] for z in others],*[x['F_upper'] for key,x in priced.items() if key not in contrasts]])
  new=[x[:3]+[priced[x[1]]['F_upper']] if x in held else x for x in live]
  assert {x[1] for x in held}<={*priced}
  a=[(tab,sql,list(ks),h) for (tab,sql,ks),h in sorted(locks.items(),key=lambda x:repr(x[0]))]
  rows.append(dict(rank_table=t,model=m,winner=w,F=inc['F'],live_rank_sha256=rh,live_q_sha256=ph,
      live_edges=live,held_edges=held,new_edges=new,archive_locks=a,recorded_only=True,coverage_complete=False,
      global_certified=False,maximum_possible_F=maximum,proof=dict(source_locks=source,
          exact_caps=priced,positive_alternate_route_contrasts=contrasts,archived_edges=sorted(keys,key=repr),
          numerically_charged_alternate_branches_without_admission=True,other_documented_candidates=others)))
print(json.dumps(dict(records=sorted(rows,key=lambda x:(x['rank_table'],x['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
