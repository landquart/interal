"""Recompute exact recorded comparison for jurisdiction using whole-source upper bounds only."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
T=Path(__file__).parent
C,B,U=map(Path,sys.argv[1:]); db=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(n):return json.loads(gzip.decompress((T/n).read_bytes()))
def h(b):return hashlib.sha256(b).hexdigest()
def get(t,w,args):
 x,=db.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),[t,w,list(args),h(x.encode())]
def norm(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
B0,U0=B.read_bytes(),U.read_bytes()
bn='en/bnc-clean2.lemmatized_spacy_ipm6.json';uk='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
assert h(B0)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f' and h(U0)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
for name,body in ((bn,B0),(uk,U0)):assert db.execute('select sha256 from ipm_source where id=?',(name,)).fetchone()==(h(body),)
b={w:D(str(v)) for z in json.loads(B0).values() for w,v in z.items()}
u={w:D(str(v)) for z in json.loads(U0).values() for w,v in z.items()}
bp=J('jur-bnc.json.gz');uw=J('jur-uk.json.gz');W=uw['targets'];ss=J('jur-subs.json.gz');raw=J('jur-native.json.gz')
assert (uw['raw_rows'],uw['raw_total'],uw['inferred_denominator'],uw['approved_rows'])==(10938989,2128165157,1774340186,133124)
def up(x):return D(x).quantize(D('.000001'),rounding=ROUND_CEILING)
def ipm(n,den):return D(n)*1000000/den
def integral(n,den):return ipm(n,den).quantize(D('.000001'),rounding=ROUND_HALF_UP)
BNCN=95796123; UKN=1774340186
def raw_bnc(term):
 z=bp[term];count=sum(z['spellings'].values());bins=sum(min(v[1:]) for v in z['cooccurrence_bins'])
 assert count==z['raw_shell_count'] and bins==z['cooccurrence_upper_token_count']
 return count,bins
def raw_uk(*terms):
 raw={}; app={}
 for term in terms:
  x=W[term]
  assert x['raw_count']==sum(z[2] for z in x['raw_exact']) and x['approved_count']==sum(z[1] for z in x['approved_exact'])
  for z in x['raw_exact']:
   assert raw.get(z[0],z)==z;raw[z[0]]=z
  for k,v in x['approved_exact']:
   assert app.get(k,v)==v;app[k]=v
 for key,v in app.items():
  assert integral(v,UKN)==u[key]
 return sum(z[2] for z in raw.values()),sum(u[key] for key in app)
def sub(which):
 z=ss[which]; den=z['normative_denominator']; orig=z['native_reread_rows'];ap=z['approved_hits']
 assert db.execute('select sha256 from ipm_source where id=?',(z['source'],)).fetchone()==(z['approved_sha256'],)
 expected={'2016':(534751689,'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',2693),'2018':(690871569,'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',3479)}
 d,hh,co=expected[which];assert den==d and z['raw_sha256']==hh
 base=sum(v for _,s,v,_ in orig if s in {'jurisdiction','jurisdictions'});assert base==co
 [(_,word,approved)]=ap;assert word=='jurisdiction' and integral(base,den)==D(approved)
 # The two original exact English noun surface bins recreate the same approved lemma count.
 # We charge the entire original union even if dash variants were used instead to form the phrase.
 return up(ipm(sum(a[2] for a in orig),den)),dict(already_matched_approved_IPM=approved,same_source_native_exact_lemma_tokens=base,compatible_positive_observations=orig)
case={}
def reff(w0,p0,line,sense):
 j,=[a for a in raw if a['word']==w0 and a['pos']==p0];assert j['line']==line and len(j['senses'])==1 and j['senses'][0]['glosses']==[sense]
 if w0=='summary jurisdiction':
  assert j['etymology_text']=='Compound of summary + jurisdiction.' and not j['forms']
 else:assert j['etymology_text'].endswith('From jurisdictional + -ly.') and not j['forms']
 ref=w0+'\t'+p0;cs,lk=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:jur' AND json_extract(payload,'$.reference')=?",(ref,))
 a,=cs['slots'];assert cs['source_articles']==1 and not cs['supplementary_slots']
 assert cs['v181_whole_typed_model']=='stage643:model:jur:en:latin-pivot:jurisdictio' and a['status']=='documented_formation_admission_separate' and not a['holds']
 assert a['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',line,0,j['sha256'],j['senses'][0]['id']]
 assert a['glosses']==[sense];return ref,lk
refa,la=reff('jurisdictionally','adv',317653,'In a jurisdictional way.')
refs,ls=reff('summary jurisdiction','noun',1329239,'The authority of a court of law to summarily issue a conviction, typically for a petty crime, without requiring a trial by jury.')
aba,abb=raw_bnc('jurisdictionally'); B1=up(ipm(aba+abb,BNCN)+sum(v for w,v in b.items() if 'jurisdictional' in norm(w)))
asum,b1=raw_bnc('summaryjurisdiction'); asu2,b2=raw_bnc('summaryjurisdictions')
assert asum==asu2==0 and (b1,b2)==(428,119)
B2=up(ipm(b1+b2,BNCN)+sum(v for w,v in b.items() if 'summaryjurisdict' in norm(w)))
W1=raw_uk('jurisdictionally','split-jurisdiction','split-jurisdictions');W2=raw_uk('summaryjurisdiction','summaryjurisdictions','split-jurisdiction','split-jurisdictions')
U1,U2=(up(ipm(c,UKN)+ap) for c,ap in (W1,W2))
S16,s16=sub('2016');S18,s18=sub('2018')
rec=[]
M='stage643:model:jur:en:latin-pivot:jurisdictio';Q='stage643_current_recorded_pool'
for tab in ('stage643_model_rank','stage643_working_rank'):
 r,rr=get(tab,'model=?',(M,));q,qq=get(Q,'rank_table=? AND model=?',(tab,M));a,aa=get('stage643_original_cap_model_disposition','rank_table=? AND model=?',(tab,M))
 assert q['status']==r['current_recorded_pool_status']=='recorded_competitor_not_strictly_bounded' and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and not (r['open_internal_competitors'] or r['open_prior_competitors'])
 assert q['recorded_competitors']==a['recorded_competitors']==q['unbounded_or_overlapping_recorded_competitors']
 assert {x[1] for x in q['recorded_competitors']}=={refa,refs} and len(q['recorded_competitors'])==2
 win='et11:lexeme:5713';wc,=[w for w in r['documented_candidates'] if w['lexeme']==win]
 assert wc['typed_frequency'] and wc['F'][0]==q['representative_F_lower']==46.91876802407811
 holds={v['candidate']:v['nonpoint_sources'] for v in a['external_blocker_source_intervals']}
 def f(v):return min(D(100),D(100)*(1+v).ln()/D(301).ln())
 def bound(ref,B,U,S,d):
  original=holds[ref];assert original[bn]==original[uk]==[0,None] and set(original)=={bn,uk,ss['2016']['source'],ss['2018']['source']}
  return float(up((f(B)+f(U)+f((S[0]+S[1])/2))/3)),dict(previous_IPM=original,comparison_only_upper_IPM={bn:str(B),uk:str(U),ss['2016']['source']:str(S[0]),ss['2018']['source']:str(S[1])},**d)
 sa,pa=bound(refa,B1,U1,(D('.005610'),D('.004342')),dict(BNC_joined_and_split=[aba,abb],UK_conservative_union_tokens=W1[0]))
 sb,pb=bound(refs,B2,U2,(S16,S18),dict(BNC_grouped_singular_plus_plural=[b1,b2],UK_conservative_union_tokens=W2[0],subtitle_exact_source_duplicate_proofs=[s16,s18]))
 assert [holds[refs][ss[k]['source']] for k in ('2016','2018')]==[[0,None],[0,None]]
 assert [holds[refa][ss[k]['source']][1] for k in ('2016','2018')]==[.00561,.004342]
 v={refa:sa,refs:sb};new=[e[:3]+[v[e[1]]] for e in q['recorded_competitors']]
 mx=max(sa,sb,*[w['F'][1] for w in r['documented_candidates'] if w['lexeme']!=win]);assert mx<wc['F'][0],(sa,sb,mx)
 rec.append(dict(rank_table=tab,model=M,winner=win,F=wc['F'],live_rank_sha256=rr[-1],live_q_sha256=qq[-1],live_edges=q['recorded_competitors'],held_edges=q['unbounded_or_overlapping_recorded_competitors'],new_edges=new,maximum_possible_F=mx,archive_locks=[aa,la,ls],recorded_only=True,coverage_complete=False,global_certified=False,proof={refa:pa,refs:pb,'source_points_written':False}))
print(json.dumps(rec,ensure_ascii=False,sort_keys=True,indent=2))
