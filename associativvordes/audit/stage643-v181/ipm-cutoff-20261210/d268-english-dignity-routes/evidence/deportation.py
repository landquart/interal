"""Read-only EN deportatio owner lineage, exact terminal contrasts, signed native phrase cap."""
from pathlib import Path
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
src,path,approved=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def abc(p):return gzip.decompress(p.with_name(p.name+".gz").read_bytes())
def j(p):return json.loads(p.read_bytes() if p.exists() else abc(p))
D='b5f5919154fc0202b88d6a81a86b74edadcce26b20e0cc205b912fb5ce8fbab3'

pins={k:hashlib.sha256(abc(path/(k+'.json'))).hexdigest() for k in ('bnc','bnc-exact','uk','dict','hermit')}
assert pins=={'bnc':'3b194deb29c0b6a8cd2e4a62d011a307c8accc88a9828fd60fc7605fd399e6f0',
'bnc-exact':'018c70df51fb0f862f117843320a844731df91e408a9aebdbe4be88ec58b1f1c',
'uk':'b9bdc07228410c9d98902b67bed76e698e29ed90a3f06287187a98ec66ecb19e',
'dict':'e0a9cf2f436582bb335d372cb0faa49ece46df08824732eebc13e8408c975cbd',
'hermit':'a806263ca2545596033117ad1d51c0dc121296fcb7ce69e36649c4866f6d1dc9'}
b,ex,u,l,s=[j(path/(t+'.json')) for t in pins]
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
old='stage643:model:port:en:prefix:away:de';m='stage643:model:port:en:latin-pivot:deportatio';FLOOR=21.083091262342613
ev,eh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=129',(old,))
assert ev['authority']=='user_direct_correction' and not ev['predecessor_owner_events'] and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
assert ev['exact_scope_routing']=={'et11:membership:9242':old,'et11:membership:9243':m}
own={}
for k,m0 in ev['exact_scope_routing'].items():
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',(k,)).fetchone()
 assert ml==m0; d0=json.loads(rrm)
 own[k]=dict(lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=d0['word'],gloss=d0['gloss'])
assert own['et11:membership:9242']['gloss']=='To comport (oneself); to behave.'
assert own['et11:membership:9243']['gloss']=='Expulsion d’un pays.'
settings={
'redeport\tverb':(1278603,'221f467676719c83e89c17cf53c375ac268321fa7ce0d67fb7afbe8157bc51a8','From re- + deport.'),
'self-deportation\tnoun':(531022,'3395478f90dd13e50e81caff84fff18bb090d377f4e78fccaa2d15e52705449c','From self- + deportation.'),
'self-deport\tverb':(531025,'4d9238d09bd5d8f1f7d63409cfbeb44d1bb396bcc866582072ec931a336cf1fa','From self- + deport.'),
'deportee\tnoun':(178801,'79eb8add16b8490f4b354a23122e88ae3d76a1f84d6074a1611cdf62d3c1d37b','From deport + -ee.'),
'deportable\tnoun':(312883,'b4143e31a4594f355d670f0d7b4f14c957f00a85147cd1195ab9bfd26fb7dd59','From deport + -able.'),
'deportable\tadj':(312882,'d408100521ed14d1f01db5e1d3c493af644a54a12ee3e48ddb8b903819e320e9','From deport + -able.')}
dc={}
for ref,(n,k,edge) in settings.items():
 w,pos=ref.split('\t');head,=[a for a in l if a['word']==w and a['pos']==pos]
 assert head['line']==n and edge in head['etymology_text']
 v,vh=p(V,'id=?',(k,));assert v['reference']==ref and len(v['slots'])==len(head['senses'])==1 and not v['supplementary_slots']
 so=v['slots'][0];sense=head['senses'][0]
 assert so['source'][1:]==[n,0,head['sha256'],sense['id']]
 assert so['status']==('documented_formation_admission_separate' if w in ('redeport','deportee') else 'prior_exact_scope_hold')
 for xx in so['holds']:
  hs,hh=p(xx['table'],'model=? AND reference=? AND reading=?',(xx['model'],ref,xx['key']))
  assert hh==xx['sha256'] and not hs['membership_admitted']
 dc[ref]=dict(article_id=n,SHA=head['sha256'],sense=(sense['id'],sense['glosses']),forms=head['forms'],census=k,census_SHA=vh,prior_status=so['status'],hold_evidence=so['holds'],direct_formation=edge)
deport,=[a for a in l if a['word']=='deport' and a['pos']=='verb']
assert [a['glosses'][0] for a in deport['senses']]==[own['et11:membership:9242']['gloss'],'To evict, especially from a country.']
decimal.getcontext().prec=55
d=decimal.Decimal;ceil=lambda x:x.quantize(d('0.000001'),rounding=decimal.ROUND_CEILING)
def cat(n):return min(d(100),d(100)*(1+n).ln()/d(301).ln())
def norm(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
def forms(t):
 f={norm(t),norm(t.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
 try:f.add(norm(t.encode('latin1').decode('utf8')))
 except UnicodeError:
  try:f.add(norm(t.encode('latin1').decode('cp1252')))
  except UnicodeError:pass
 return f
appsrc,_=p('ipm_source','id=?',('en/bnc-clean2.lemmatized_spacy_ipm6.json',));assert sha(approved)==appsrc['lock']['sha256']
app=[(w,d(str(v))) for z in j(approved).values() for w,v in z.items()]
uk=u['targets'];assert (u['raw_total'],u['raw_rows'],u['inferred_denominator'])==(2128165157,10938989,1774340186)
target='self-deportation';targetref=target+'\tnoun'
bound=ex['splits'][target]
bnc_count=bound['count'];assert bnc_count==sum(min(q[1:]) for q in bound['bin_rows'])==185
bnc_raw=ex['raw_rows']['selfdeportat'];assert bnc_raw==b[target]['spellings']
badd=sum(v for key,v in app if 'selfdeportat' in norm(key))
B=ceil(d(bnc_count+sum(bnc_raw.values()))*1000000/95796123+badd)
parts={'deportation','deportations'}
ukrow={r[0]:r for r in uk['deportation']['raw_exact'] if forms(r[1])&parts}
ukrow.update((r[0],r) for r in uk[target]['raw_exact'])
ukapp={w:count for w,count in uk['deportation']['approved_exact'] if norm(w) in parts}
ukapp.update(uk[target]['approved_exact'])
def fixedD256(x):return x.strip().casefold().strip("'\".")
D256={w:sum(r[2] for r in ukrow.values() if fixedD256(r[1])==w) for w in parts}
assert D256=={'deportation':6871,'deportations':147} and ukapp=={'deportation':6871,'deportations':148}
Uraw=sum(r[2] for r in ukrow.values())
# Verified exact upload preimage only for singular. Entire plural display still
# padded, not treated as identical merely because it differs by one.
U=ceil(d(Uraw+ukapp['deportations'])*1000000/1774340186)
subs={}
for y,z in sorted(s.items()):
 q=[r for r in z['native_reread_rows'] if norm(r[1]) in parts or 'selfdeportat' in norm(r[1])]
 sa=[r for r in z['approved_hits'] if norm(r[1]) in parts or 'selfdeportat' in norm(r[1])]
 a,=[d(r[2]) for r in sa if r[1]=='deportation']
 core=sum(r[2] for r in q if r[1] in parts);den=z['normative_denominator']
 assert core=={'2016':606,'2018':764}[y] and (d(core)*1000000/den).quantize(d('0.000001'))==a
 subs[y]=ceil(d(sum(r[2] for r in q))*1000000/den+sum(d(r[2]) for r in sa if r[1]!='deportation'))
S=sum(subs.values())/2;F=ceil((cat(B)+cat(S)+cat(U))/3);assert F<d(str(FLOOR))
ranks={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 rdc,=r['documented_candidates'];assert rdc['F']==[FLOOR,FLOOR] and rdc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors'] and r['documented_representative']=='et11:lexeme:9243'
 assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
 old_live,old_lh=p(Q,'rank_table=? AND model=?',(rank,old))
 a,e=ev['original_rank'][rank];r0=json.loads(e)['recorded_competitors']
 assert r0==old_live['recorded_competitors'] and len(r0)==6 and set(x[1] for x in r0)==set(settings)
 ar={}
 for tab in A:
  z,zh=p(tab,'rank_table=? AND model=?',(rank,old));ar[tab]=zh
  assert z['recorded_competitors']==r0
  if tab==A[0]:
   v,=[x for x in z['external_blocker_source_intervals'] if x['candidate']==targetref];assert all(x[1] is None for x in v['nonpoint_sources'].values())
 assert {x[1] for x in r0 if x[3]<FLOOR}=={'deportee\tnoun'}
 ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,archived_owner_rank_SHA=H(a),archived_owner_pool_SHA=H(e),old_archives=ar,live_legacy_pool_SHA=old_lh,all_original_records=r0)
routes={'redeport\tverb':'re- + expulsion verb deport; clear prior alternate route.',
'deportable\tadj':'The legal adjective means liable to be deported: direct expulsion verb parent + -able, not nominal deportation. Preserve institutional contrast.',
'deportable\tnoun':'Independent exact sense someone who is deportable; substantivized -able of the expulsion verb. Preserve institutional contrast.',
'self-deport\tverb':'Explicit self- + expulsion verb deport. No route through nominal -ation, but do not assign this scope to the retained behavior sense or release its contrast hold.',
'deportee\tnoun':'Existing strict archived F5.0244. Also explicit deport+-ee.',
targetref:'True possible nominal branch self- + deportation. Proof only bounds a recorded comparator, does not remove admission hold.'}
proof=dict(schema='interal-d266-port-deportatio-exact-recorded-proof/1',reference_SQLite=D,receipt_SHAs=pins,model=m,current_owner=own,original_both_projections=ranks,owner_event_SHA=eh,documented_floor=FLOOR,documented_incumbent='et11:lexeme:9243',exact_heads_and_protected_senses=dc,positive_routes=routes,
 editorial_donor_contrast={'frozen_deport_article_91784_SHA':deport['sha256'],'expulsion_slot_unassigned_to_behavior_scope':1},
 self_deportation_cap=dict(BNC_native_positive_literal_split_counts=bnc_count,BNC_joined_chunk_count=sum(bnc_raw.values()),BNC_IPM_upper=str(B),UK_exact_D256_replay_counts=D256,UK_native_terminal_and_all_joined_counts=Uraw,UK_nonidentical_approved_plural_padding_retained=ukapp['deportations'],UK_IPM_upper=str(U),subtitle_IPM_uppers={k:str(v) for k,v in subs.items()},F_upper=str(F),coverage_not_globally_verified=True),
 public_scope_sources={'nominal':'https://law.justia.com/cases/federal/district-courts/FSupp/784/738/1907835/','verbal':'https://harvardlawreview.org/wp-content/uploads/2019/05/1878-1941_Online.pdf#page=40','adjective':'https://uscode.house.gov/us/usc/119-149/t8/chapter12-subchapterII-partIV.html'},
 archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False)
print(json.dumps(proof,sort_keys=True,ensure_ascii=False,indent=2))
