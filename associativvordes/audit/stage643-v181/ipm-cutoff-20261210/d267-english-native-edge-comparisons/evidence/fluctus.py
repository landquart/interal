"""D265 read-only exact recorded comparisons, with positive native BNC/UK envelopes."""
from pathlib import Path
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
src,path,approved=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def abc(p):return gzip.decompress(p.with_name(p.name+".gz").read_bytes())
def j(p):return json.loads(p.read_bytes() if p.exists() else abc(p))
D='a8e29ba32a68993795a5aaf3899248559298eb6c61c05e1f7f9e505417f693e6'

pins={k:hashlib.sha256(abc(path/(k+'.json'))).hexdigest() for k in ('bnc','bnc-extra','uk','dict')}
assert pins=={'bnc': '92b73dae790960739ad07db027c7029938386b541a402c278d99912b6f2111b9', 'bnc-extra': '7058a84ac15602575289b3e3ec2b539910ebcf2311f37852d72523104a432da0', 'uk': '8c8498f97352e3052d017bf048e1e2c2743666522eb177c5bec5a526ff02bc35', 'dict': 'c593f79d966c735121f026673984fad6df2f07a53c0cbba21edad7c84a747bc0'}
b,x,u,lex=[j(path/(t+'.json')) for t in pins]
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
settings={'stage643:model:flu:en:latin-pivot:fluctus':(4346,28.905472232474057,5,{
'chemiflux\tnoun':(261442,'6ea5d8e2473f6e6ff52f70daa6d9fa22634295872731edfc28f799f4c4044a18'),
'fluctus\tnoun':(192438,'03050bf9d2a6a8e861d78193c2d859d438d28471c21c622b2fc87d075aeebe0f'),
'refluxate\tnoun':(610207,'2cd6bf685e09a9c2f966f0177c8aa355be1ed75c1abf73df50b5b07eb685c99d'),
'upflux\tnoun':(1332844,'db1180fdd5a6b903146cecb1ec8e9ed693d3840f0271e563e93c361e3e6949a5')}),
'stage643:model:ten:en:latin-pivot:tenax':(11750,13.240756218801234,3,{
'tenace':(133240,'fed2dfbd79194735b10663fac687dc5b87074a961c635c28532407bb26cbbee5'),
'tenace\tnoun':(133240,'fed2dfbd79194735b10663fac687dc5b87074a961c635c28532407bb26cbbee5'),
'tenaciousness\tnoun':(185038,'f8ebcb04faf59965a9e3d3a5a69be3c95403f682c834f8982ed3a536bb646de5')})}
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
configs={
'chemiflux':('chemi',{'chemi'},['chemiflux']),
'fluctus':('fluc',{'fluctus','flucti','fluctuses'},['fluctus','flucti']),
'refluxate':('reflux',{'reflux','refluxes'},['refluxat']),
'upflux':('flux',{'flux','fluxes'},['upflux']),
'tenace':('tenace',{'tenace','tenaces'},['tenace']),
'tenaciousness':('tenacious',{'tenacious'},['tenaciousness'])}
def grouped(a):
 assert a['cooccurrence_upper_token_count']==sum(min(r[1:]) for r in a['cooccurrence_bins'])
 return a['cooccurrence_upper_token_count']
out={}
for m,(inc,FLOOR,N,subjects) in settings.items():
 dct={};caps={}
 for ref,(n,k) in subjects.items():
  w,tag,pos=ref.partition('\t');head,=[a for a in lex if a['word']==w and (not tag or a['pos']==pos)]
  assert head['line']==n
  v,vh=p(V,'id=?',(k,));assert v['reference']==w+'\tnoun' and len(v['slots'])==len(head['senses'])==1 and len(v['supplementary_slots'])==(w=='fluctus') and all(q['status']=='supplemental_source_only' and q['glosses']==head['senses'][0]['glosses'] for q in v['supplementary_slots'])
  so=v['slots'][0];sense=head['senses'][0]
  assert so['source'][1:]==[n,0,head['sha256'],sense['id']]
  assert so['status']==('prior_exact_scope_hold' if w=='chemiflux' else 'documented_formation_admission_separate')
  dct[ref]=dict(article_id=n,SHA=head['sha256'],sense=(sense['id'],sense['glosses']),forms=head['forms'],census=k,census_SHA=vh,supplementary_slots=v['supplementary_slots'],prior_status=so['status'],direct_formation=head['etymology_text'],bare_is_independent_archived_edge=not tag)
  sx,parts,keys=configs[w]
  count=b[w]['raw_shell_count'];co=grouped(b[w])
  if w=='fluctus':
   assert any('flucti'==norm(r['form']) for r in head['forms'])
   count=x[w]['raw_shell_count']
  if w=='upflux':co+=grouped(x['upfluxes'])
  if w=='tenaciousness':
   # narrow registered noun shell; the intact upstream broader tenacious body was audited.
   assert not any('tenaciousness' in norm(z) for z in b[w]['spellings'])
   count=0
  badd=sum(v for key,v in app if any(pat in norm(key) for pat in keys))
  assert count+co>0
  B=ceil(d(count+co)*1000000/95796123+badd)
  raw={r[0]:r for r in uk[w]['raw_exact']} if w!='tenace' else {}
  adv=dict(uk[w]['approved_exact']) if w!='tenace' else {}
  vv=uk[sx]
  def relevant(x):
   if forms(x)&parts:return True
   # Potential punctuation-delimited instances with extra fragments:
   # retain every raw token beginning with the candidate, including slash.
   return w=='tenace' and any(v.startswith('tenace') for v in forms(x))
  raw.update((r[0],r) for r in vv['raw_exact'] if relevant(r[1]))
  adv.update((k,z) for k,z in vv['approved_exact'] if relevant(k))
  rc=sum(r[2] for r in raw.values());ac=sum(adv.values())
  assert rc>0
  U=ceil(d(rc+ac)*1000000/1774340186)
  caps[ref]=dict(BNC_IPM_upper=str(B),native_joined_BNC_counts=count,BNC_grouped_split_positive=co,BNC_approved_padding=str(badd),UK_IPM_upper=str(U),UK_padded_counts=ac,UK_native_counts=rc,
                 UK_optional_split_support=sorted(parts),notes='Positive conservative orthographic envelope, no source point or new absence-based zero.')
 ranks={}
 for rank in ('stage643_model_rank','stage643_working_rank'):
  r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
  dc,=[v for v in r['documented_candidates'] if v['lexeme']==f'et11:lexeme:{inc}']
  assert dc['F']==[FLOOR,FLOOR] and dc['typed_frequency'] and live['representative_F_lower']==FLOOR
  assert all(v['F'][1]<FLOOR for v in r['documented_candidates'] if v is not dc) and r['documented_representative']==f'et11:lexeme:{inc}'
  assert live['status']=='recorded_competitor_not_strictly_bounded' and not live['coverage_complete'] and not live['global_certified']
  assert not r['open_prior_competitors'] and not r['open_internal_competitors']
  ar={};rows=live['recorded_competitors'];old_b=None;v58=None
  if 'fluctus' in m:
   pri,ph=p('stage643_v58_exact_wrong_latin_donor_rank_guards','rank_table=? AND model=?',(rank,m))
   assert pri['scope_only_wrong_model_no_membership_frequency_or_spelling_change']
   assert pri['primary_source_guard_manifest']=='7204c3e9f1e1d62d17444a8d4bc5ae7c6ef769dd4bd6e74ddf2582094324b235'
   removed=pri['exact_removed_comparison_rows'];assert [z[1] for z in removed]==['fluxbrane\tnoun','fluxonium\tnoun','fluxtube\tnoun']
   v58=dict(evidence=pri,payload_SHA=ph)
  else:removed=[]
  assert len(rows)==N and set(z[0] for z in rows)=={'external'} and set(z[1] for z in rows if z[3]>=FLOOR)==set(subjects)
  for tab in A:
   z,zh=p(tab,'rank_table=? AND model=?',(rank,m));ar[tab]=zh
   old=z['recorded_competitors'];assert len(old)==N+len(removed)
   assert [z[:3] for z in old if z not in removed]==[z[:3] for z in rows] and all(z in old for z in removed)
   if old_b is None:old_b={v['candidate']:v['nonpoint_sources'] for v in z['external_blocker_source_intervals']}
  nout={}
  for ref,nx in caps.items():
   h=old_b[ref];sv=[d(str(v[1])) for k,v in h.items() if 'hermit_' in k];assert len(sv)==2
   S=sum(sv)/2
   F=ceil((cat(d(nx['BNC_IPM_upper']))+cat(S)+cat(d(nx['UK_IPM_upper'])))/3)
   assert F<d(str(FLOOR))
   nout[ref]=dict(**nx,F_upper=str(F),archived_subtitle_bounds={k:v for k,v in h.items() if 'hermit_' in k},strict=True)
  ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,all_original_edges=old,current_edges=rows,archive_SHAs=ar,prior_v58=v58,candidate_bounds=nout)
 out[m]=dict(projections=ranks,F_floor=FLOOR,incumbent=f'et11:lexeme:{inc}',exact_frozen_roster=dct,all_strict=True)
notes={'chemiflux':'IUPAC prints chemiflux as abbreviation of chemical flux, a synonym not an alternate spelling; protected formation stays held.',
'fluctus':'IAU prints Fluctus/fluctūs, same folded shell; frozen plural flucti also included. No diversion to fluxus.',
'upflux':'Abstract temporal counts include up + flux(s), although specialist originals show joined and hyphenated.', 
'tenace':'NED documents plural tenaces and authentic Swift 1710 ten-ace. Both normalized boundaries covered, and the optional BNC ten x ace is charged as extra overcount; no independent lexical phrase ten ace inferred merely from the separate numbers/ranks. Preserve bare and typed archivals.'}
sources={'fluctus':'https://planetarynames.wr.usgs.gov/DescriptorTerms','chemiflux':'https://goldbook.iupac.org/terms/view/C01024','tenace':'https://wehd.com/94/Tenace.html','upflux':'https://onlinelibrary.wiley.com/doi/pdfdirect/10.1029/98JE01048#page=19'}
print(json.dumps(dict(schema='interal-d265-fluctus-tenax-recorded-proof/1',reference_SQLite=D,receipt_SHAs=pins,models=out,notes=notes,publisher_evidence=sources,archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
