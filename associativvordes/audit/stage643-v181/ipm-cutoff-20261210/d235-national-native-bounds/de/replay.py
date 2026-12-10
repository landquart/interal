import sys,json,hashlib,gzip,sqlite3,collections,math
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP,ROUND_FLOOR
db,raw,lut,clean,native,bilingual=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
H=dict(raw='a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc',lookup='0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884',clean='9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2',native='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',bilingual='e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520')
def req(x):
 if not x: raise ValueError('proof guard failed')
for k,p in zip(H,(raw,lut,clean,native,bilingual)):req(file_sha(p)==H[k])
lookup=json.load(gzip.open(lut,'rt')); C=collections.Counter(); W=[]; rawmass=0
def valid(w):return bool(w) and len(w)<=45 and w.isalpha()
with raw.open('rb') as f:
 for i,b in enumerate(f,1):
  surface,c=b.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1); c=int(c); rawmass+=c
  a=surface.lower().strip()
  if not valid(a):continue
  v=lookup.get(a) or a
  if isinstance(v,(list,tuple)):v=v[0] if v else a
  k=str(v).lower().strip()
  if not valid(k):k=a
  C[k]+=c
  if k in ('interaktion','interaktionismus') or a in ('interaktion','interaktionismus'):W.append([i,surface,k,c,sha(b)])
D=sum(C.values());req((i,rawmass,D)==(1157685,156169536,155349177))
def ipm(n,rounding):return float((Decimal(n)*1000000/Decimal(D)).quantize(Decimal('.000001'),rounding=rounding))
hist={str(i):{w:ipm(n,ROUND_HALF_UP)} for i,(w,n) in enumerate(sorted(C.items(),key=lambda z:(-z[1],z[0])),1)}
hh=sha(json.dumps(hist,ensure_ascii=False,separators=(',',':')).encode());req(hh=='55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2')
req(W==[[27996,'interaktion','interaktion',153,'d659e480b431a3fcf24ee4cb3297ec7af30b8003b238dd1bfc7b9d81580e68c9']]);del C,hist,lookup
data=json.loads(clean.read_bytes());req(len(data)==817871 and data['22655']=={'interaktion':.984878});del data
lex=[]
for p,n in [(native,1344153),(bilingual,371793)]:
 rows=[]
 with gzip.open(p,'rb') as f:
  for i,b in enumerate(f,1):
   if b'Interaktion' not in b and b'interaktion' not in b:continue
   r=json.loads(b); w=r.get('word','')
   if w.lower() not in ('interaktion','interaktionismus') or r.get('lang_code')!='de':continue
   rows.append(dict(line=i,word=w,POS=r.get('pos'),sha=sha(b),sha_body=sha(b.rstrip(b'\n')),glosses=[s.get('glosses') for s in r.get('senses',[])]))
 req(i==n)
 exact=[r for r in rows if r['word'].lower()=='interaktion'];req(len(exact)==1 and exact[0]['POS']=='noun' and exact[0]['word']=='Interaktion')
 lex.append(rows)
c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
sc='et11:membership:1579'; model='stage643:model:ag:de:prefix:between:inter:postroot:action:tion'; old=model.split(':postroot')[0]; other='stage643:model:inter:de:compound:inter-actio'
m=json.loads(c.execute('select payload from membership where id=?',(sc,)).fetchone()[0]); req(m['documented_model']==model and m['source']['initial_review']['literal_source_reading_keys']==['de:76173:'+lex[0][0]['sha']])
req(c.execute('select model_id,typed_frequency from binding where membership_id=?',(sc,)).fetchone()==(model,0))
obs={r[1]:list(r[3:5]) for r in c.execute('select * from stage643_membership_ipm where scope=?',(sc,))}
sid='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'; req(obs[sid]==[0,.984878]);lo=min(ipm(153,ROUND_FLOOR),.984877);obs[sid][0]=lo
dlex='de/dlexdb.lemma.cleaned_ipm6.json'; deu='de/deu_lemma_rank_word_ipm_corrected.json'; web='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
def F(A):
 return [math.fsum(100*math.log1p(x)/math.log(301)*(.30/math.fsum([.30]*3)) for x in ((A[dlex][j]+A[deu][j])/2,A[sid][j],A[web][j])) for j in (0,1)]
pool={}; key='Interaktionismus\tnoun'; rival={dlex:[0,.204377],deu:[0,.310813],web:[0,.259965],sid:[0,0.]}; eff=F(rival)[1]
for t in ('stage643_model_rank','stage643_working_rank'):
 p=c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,model)).fetchone()[0]
 pp=json.loads(p); req(pp['status']=='coverage_recheck_required' and not pp['coverage_complete'] and pp['recorded_competitors']==[['external',key,66.66666666666667,eff]])
 a=json.loads(c.execute('select payload from stage643_original_cap_model_disposition where rank_table=? and model=?',(t,other)).fetchone()[0]); req(a['external_blocker_source_intervals']==[dict(F_upper=eff,candidate=key,nonpoint_sources=rival)])
 ap=json.loads(c.execute('select payload from stage643_original_cap_model_disposition where rank_table=? and model=?',(t,old)).fetchone()[0]);req(ap['recorded_competitors']==pp['recorded_competitors'])
 pool[t]=dict(current_pool_sha256=sha(p.encode()),recorded_competitors=pp['recorded_competitors'])
req(F(obs)[0]>eff)
print(json.dumps(dict(parent_db_sha256=file_sha(db),input_hashes=H,uncleaned_output_sha256=hh,rows=1157685,raw_hermit_rows=1157685,normalizer=D,raw_mass=rawmass,scope=sc,model=model,other_membership='et11:membership:373',source=sid,IPM=obs[sid],F=F(obs),sense_IPM_certified=False,observations=obs,unique_corpus_event=W,same_event_separate_family_membership_no_sum=True,exact_dictionary_rows=lex,rival_interval=rival,rival_F_upper=eff,coverage=pool,rank_allowed=False,international='hold: no exact independently verified original tagged source/lexeme scope, no transfer'),ensure_ascii=False,sort_keys=True,indent=2))
