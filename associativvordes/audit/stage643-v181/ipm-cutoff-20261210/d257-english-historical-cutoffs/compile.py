"""Audit exact archived routes; bound shared rivals without moving a membership."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata,decimal,subprocess
from pathlib import Path
P=Path(__file__).parent/'evidence'; dbfile,bfile,ufile=map(Path,sys.argv[1:])
db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def replay(fn,*args):
 return json.loads(subprocess.check_output([sys.executable,str(P/fn),str(dbfile),*map(str,args)]))
C='stage643_v181_reconciled_census'; Q='stage643_current_recorded_pool'
O='stage643_owner_postroot_batch_model_split'; A='stage643_original_cap_model_disposition'
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'; U='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
def norm(w):
 repaired=w.encode('latin1',errors='ignore').decode('utf8',errors='ignore') if 'â' in w else w
 return ''.join(x for x in unicodedata.normalize('NFKD',repaired.casefold()) if 'a'<=x<='z')
B,UK=bfile.read_bytes(),ufile.read_bytes()
for name,body,sha in ((S,B,'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'),(U,UK,'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b')):
 assert H(body)==sha and db.execute('select sha256 from ipm_source where id=?',(name,)).fetchone()==(sha,)
b=[(x,float(v)) for row in json.loads(B).values() for x,v in row.items()]
u=[(x,float(v)) for row in json.loads(UK).values() for x,v in row.items()]
bn=J(P/'bnc-target.json.gz'); uk=J(P/'uk-target.json.gz')['targets']
locks=[]
def get(table,where,params,pin=None):
 row,=db.execute('select payload from '+table+' where '+where,params).fetchone()
 h=H(row.encode())
 if pin is not None:assert h==pin,(table,params,h,pin)
 locks.append([table,where,list(params),h]);return json.loads(row)
def census(ref,pin=None):
 return get(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(ref,),pin)
def ar(t,m,pins):
 got={k:get(k,'rank_table=? AND model=?',(t,m),v) for k,v in sorted(pins.items())}
 assert all(z['recorded_competitors']==got[A]['recorded_competitors'] for z in got.values())
 return got[A]
def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
def cap(n,den,approved):
 D=decimal.Decimal
 return float((D(n)*1000000/den+sum(D(str(x)) for x in approved)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING))
def bound(word,src):
 p=bn[word]; nc=p['raw_shell_count']; sc=p['cooccurrence_upper_token_count']; stem=p['maximum_character_shell_only']
 assert sum(p['spellings'].values())==nc and sum(min(row[1:]) for row in p['cooccurrence_bins'])==sc
 bcap=cap(nc+sc,95796123,[v for w,v in b if stem in norm(w)])
 z=uk[word]; keys=[word]; restrict=lambda w: True; extra=lambda w:False
 if word in ('nonprosecution','reprosecution'):
  keys+=['prosecution']; restrict=lambda w: norm(w) in ('prosecution','prosecutions');extra=restrict
 if word=='overprosecute':
  keys+=['prosecution'];restrict=lambda w:any(p in norm(w) for p in ('prosecute','prosecuting'));extra=restrict
 raw={}
 for k in keys:
  rows=uk[k]['raw_exact']
  assert len({x[0] for x in rows})==len(rows) and sum(x[2] for x in rows)==uk[k]['raw_count']
  for x in rows:
   if k==word or restrict(x[1]):
    assert raw.get(x[0],x)==x
    raw[x[0]]=x
 uc=cap(sum(x[2] for x in raw.values()),1774340186,[v for w,v in u if z['filter'] in norm(w) or extra(w)])
 assert src[S]==src[U]==[0,None] and len(src)==4
 sub=[x[1] for n,x in src.items() if 'hermit' in n];assert len(sub)==2 and all(x==0 for x in sub)
 return math.fsum((f(bcap),f(uc),f(math.fsum(sub)/2)))/3,dict(BNC_upper_IPM=bcap,UK_upper_IPM=uc,source_profile=src,source_counts_as_bounds_only=True,UK_raw_positive_rows=len(raw),UK_raw_tokens=sum(x[2] for x in raw.values()),BNC_raw_overinclusive_tokens=nc+sc)
rows=[]
def finish(t,m,w,F,rh,qh,archives,reasons):
 r=get(t,'model=?',(m,),rh);q=get(Q,'rank_table=? AND model=?',(t,m),qh)
 assert r['documented_representative']==q['documented_representative']==w
 assert q['status']=='coverage_recheck_required' and r['new_or_changed_model_competitor_coverage_requires_recheck']
 assert {tuple(a['edge']) for a in reasons}==set(map(tuple,archives)) and len(reasons)==len(archives)
 vv=[a['maximum_F'] for a in reasons if 'maximum_F' in a]+[a[-1] for a in q['recorded_competitors']]+[x['F'][1] for x in r['documented_candidates'] if x['lexeme']!=w]
 mx=max(vv)
 assert mx<F[0],(m,mx,F)
 rows.append(dict(rank_table=t,model=m,winner=w,F=F,live_rank_sha256=rh,live_q_sha256=qh,
    live_edges=q['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False,
    maximum_possible_F=mx,archive_locks=list(locks),proof=dict(all_archived_edges=reasons,source_points_written=False)))
 locks.clear()
for p in replay('definition.py')['rows']:
 t=p['rank_table'];m=p['model'];old='stage643:model:fin:en:prefix:limit:de'
 get(O,'legacy_model=?',(old,),p['owner_event_pins']['base'])
 for v in (147,165):get(O+'_history','legacy_model=? AND revision=?',(old,v),p['owner_event_pins'][str(v)])
 a=ar(t,old,p['archive_hashes']);reasons=[]
 for y in p['all_archived_edges']:
  z=y['edge']; mode=y['disposition']
  if 'scope' in y:
   census(z[1],y['scope']['census_sha256'])
   get(Q,'rank_table=? AND model=?',(t,y['live_carrier']),y['live_carrier_sha256'])
  if 'V10_sha256' in y:
   get('stage643_v10_exact_scope_rank_pruning','rank_table=? AND model=? AND scope=?',(t,old,z[1]),y['V10_sha256'])
  record=dict(edge=z,reason=mode)
  if z[1]=='definitionless\tadj':
   record['maximum_F'],record['bound']=bound('definitionless',y['source_IPM'])
   record['protected_scope_remains_held']=True
  elif y.get('live_carrier',p['model'])==p['model']:record['maximum_F']=z[-1]
  else:assert 'different exact terminal branch' in mode
  reasons.append(record)
 finish(t,m,p['winner'],p['F'],p['rank_hash'],p['pool_hash'],a['recorded_competitors'],reasons)
for p in replay('audit.py',P/'frozen-heads.json'):
 t=p['rank_table'];m=p['model'];old='stage643:model:mir:en:prefix:direction:ad'
 for v in (126,151):get(O+'_history','legacy_model=? AND revision=?',(old,v),p['owner_pins'][str(v)])
 a=ar(t,old,p['archive_pins']);reasons=[]
 for y in p['all_archived_edges']:
  z=y['edge'];record=dict(edge=z,reason=y['decision'])
  if 'prior_source_IPM' in y:
   record['maximum_F'],record['bound']=bound('admirate',y['prior_source_IPM'])
   census('admirate\tverb',y['census']['census_sha256'])
  elif 'retained_F_upper' in y:record['maximum_F']=y['retained_F_upper']
  else:
   assert z[1] in ('admirableness\tnoun','admirability'); record['documented_distinct_route']=y.get('dictionary') or y['evidence']
  reasons.append(record)
 finish(t,m,p['winner'],p['F'],p['current_rank_sha256'],p['current_pool_sha256'],a['recorded_competitors'],reasons)
pr=J(P/'prosecution.json')
with gzip.open(P/'raw.json.gz','rb') as raw:
 native=raw.read()
assert H(native)=='ba7ceb59001d5234164b1e9e8bb3d8ac9f676c9c1b731d54fafdfe6f0cf89db1'
docs=[x for x in json.loads(native) if x['word'].casefold()=='pursue']
source,=docs
locked=pr['head_documents']['pursue']
assert all((source['sha256']==locked['article_sha256'],source['line']==locked['head_line'],source['pos']==locked['pos']))
assert [[i,x['id'],x['glosses']] for i,x in enumerate(source['senses'])]==locked['senses']
assert locked['formative'] in source['etymology_text']

for p in pr['projections']:
 t=p['rank'];m='stage643:model:sequ:en:latin-pivot:prosecutio';old='stage643:model:sequ:en:prefix:forward:pro'
 for x in p['historic_owner']:get(O+'_history','legacy_model=? AND revision=?',(old,x['revision']),x['owner_sha'])
 a=ar(t,old,p['archive_hashes']);assert a['recorded_competitors']==p['all_old_edges']
 src={e['candidate']:e['nonpoint_sources'] for e in a['external_blocker_source_intervals']}
 reasons=[]
 for z in p['all_old_edges']:
  w=z[1].split('\t')[0]
  r=dict(edge=z)
  if w in ('nonprosecution','reprosecution','overprosecute'):
   r['maximum_F'],r['bound']=bound(w,src[z[1]])
   r['reason']='Keep independently archived rival, with a conservative whole spelling and split ceiling.'
  elif w=='pursue':
   j=pr['head_documents']['pursue'];assert j['head_line']==40513 and len(j['senses'])==7 and 'from Latin prōsequor' in j['formative']
   assert j['senses'][5][2]==['To act as a legal prosecutor.']
   r.update(reason=pr['recognized_donor_route_differences']['pursue'],exact_primary_article=j,publisher_snapshots=pr['publisher_snapshots'])
  elif w=='prosecutable':
   j=census(z[1]);assert j['v181_whole_typed_model']==old and all(s['model']==old and s['status']=='documented_formation_admission_separate' and not s['holds'] for s in j['slots'])
   r.update(reason='Independent documented verbal prosecute + -able, not nominal prosecution.')
  else:
   assert w=='prosecutorial';r.update(reason='Retain archived upper without ruling on branch.',maximum_F=z[-1])
  reasons.append(r)
 floor=50.62959370619177
 finish(t,m,'et11:lexeme:10536',[floor,floor],p['live_rank_sha'],p['live_pool_sha'],a['recorded_competitors'],reasons)
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
