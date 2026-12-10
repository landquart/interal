"""Recompute exact Russian HeRMIT pre-filter envelopes for two documented rivals."""
from pathlib import Path
import collections, json, re, sqlite3, sys, unicodedata
from decimal import ROUND_CEILING
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,need,count_ipm,quant,recalc,RANKS,documented
RAW='32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30'
APP='2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733'
SID='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
DEN=152944432
SPECS=(
 ('репортёрчик','s642:lexeme:4a1ebfff3132f57309ca3dcdb5beabb1a8653c26a0b7d539806e0d5c0c1254ac','port:ru:documented-postroot:report-er','et11:lexeme:9324',
  'репорт[её]рчик','88aa3072e52ac1149f7ec5dd3b8cdf3127313bc317566225e0641ec4b6ede6bf',
  'All conforming noun inflections retain репортёрчик, allowing е/ё and counting compound tokens.'),
 ('атрибутный','s642:lexeme:20155528497ff9f6e979884a60be6b8744c45d80986942ceaa6bd08ca25b67fd','tribu:ru:documented-postroot:attributus','et11:lexeme:12289',
  'атрибут(?:н|ен)','61a2ba5dca8917d989f20e87102496bfdebf5898be1b66260628f84a4e5e6398',
  'Conservative preimage includes full adjective stem атрибутн and the potential epenthetic short stem атрибутен.'),
)
def key(s):return unicodedata.normalize('NFC',s).casefold()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def scan(raw,app):
 need(sha(raw)==RAW and sha(app)==APP,'source drift')
 den=0; row_count=0; counts=collections.Counter(); obs=[[] for _ in SPECS]; aprov=[[] for _ in SPECS]
 pats=[re.compile(x[4]) for x in SPECS]
 with raw.open(encoding='utf-8') as f:
  for row_count,row in enumerate(f,1):
   w,n=row.rsplit(maxsplit=1); n=int(n); need(n>0,'nonpositive raw token count')
   counts[n]+=1; q=w.lower().strip()
   if q.isalpha() and len(q)<=45:den+=n
   for k,p in enumerate(pats):
    if p.search(key(w)):obs[k].append([row_count,w,n])
 for rank,v in json.loads(app.read_text()).items():
  for w,x in v.items():
   for k,p in enumerate(pats):
    if p.search(key(w)):aprov[k].append([rank,w,x])
 need((row_count,den)==(1423050,DEN) and counts[1]>0,'raw source census')
 need(obs==[[],[]] and aprov==[[],[]],'preimage changed')
 return {'raw_rows':row_count,'raw_singletons':counts[1],'denominator':den,'raw_sha256':RAW,'approved_sha256':APP,
         'positive_raw_preimage':obs,'positive_approved_preimage':aprov}
def compile(db,src):
 import hashlib
 out=[]
 cfg={s:{'category':t} for s,t in db.execute("select id,category from ipm_source where language='ru' and available=1")}
 need(db.execute('select sha256 from ipm_source where id=?',(SID,)).fetchall()==[(APP,)],'approved source authority')
 for word,i,m,w,pat,h,reason in SPECS:
  m='stage643:model:'+m
  mid,sid,p=db.execute('select id,sense_id,payload from membership where lexeme_id=?',(i,)).fetchone()
  z=json.loads(p)
  need(hashlib.sha256(p.encode()).hexdigest()==h and z['documented_model']==m and z['word']==word
      and z['source']['intake_identity']['source_aliases']==[],'exact morphology scope')
  need(db.execute('select membership_id,model_id from binding where membership_id in (select id from ipm_scope where lexeme_id=?)',(i,)).fetchall()==[(mid,m)],'binding drift')
  need(not db.execute('select scope from direct_preferred_model where lexeme_id=?',(i,)).fetchall(),'unexpected direct preferred model')
  prior=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,SID)).fetchall()
  need(prior==[(0.0,None,None,'unknown_upper')],'source interval prior')
  ipm={s:[lo,hi] for s,lo,hi in db.execute('select source_id,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=?',(i,))}
  F0,_=recalc(cfg,ipm)
  cap=quant(count_ipm(1,DEN),ROUND_CEILING) # Positive conservative padding; do not write an absence as a certified zero.
  ipm[SID]=[0.,cap]; F,cats=recalc(cfg,ipm)
  projections={}
  for t in RANKS:
   rows=db.execute(f"select model,payload from {t} where exists(select 1 from json_each({t}.payload,'$.documented_candidates') where json_extract(value,'$.lexeme')=?)",(i,)).fetchall()
   need(len(rows)==1 and rows[0][0]==m,'rank reuse outside current target')
   q=json.loads(rows[0][1]); b=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0])
   ds={z['lexeme']:z['F'] for z in q['documented_candidates']}
   need(ds[i]==F0 and q['documented_representative'] is None and b['documented_representative'] is None and
        q['new_or_changed_model_competitor_coverage_requires_recheck'] and
        b['recorded_competitors']==[] and b['strict_recorded_representative'] is None,'prior rank drift')
   ds[i]=F
   bounds,poss,win=documented(ds)
   need(win==w,'not a unique documented winner')
   projections[t]={'model':m,'winner':win,'floor':ds[w][0],
       'highest_documented_rival_upper':max(v[1] for l,v in ds.items() if l!=w),
       'documented_model_F':bounds,'coverage_recheck_retained':True}
  out.append(dict(lexeme=i,word=word,model=m,membership=mid,sense=sid,stem_pattern=pat,stem_closure=reason,
      source_id=SID,IPM=[0.,cap],prior_F=F0,F=F,all_sources=ipm,categories=cats,projections=projections))
 return {'schema':'stage643-d208-two-ru-exact-subtitle-envelopes/1','sources':src,'envelopes':out,'global_certified':False,
        'scope':'Accepted frequency list preimage only; neither a zero count in the unobserved language nor exact sense IPM. Full pool coverage recheck remains open.'}
if __name__=='__main__':
 db,raw,app,out=map(Path,sys.argv[1:])
 with ro(db) as c:
  out.write_text(J(compile(c,scan(raw,app)))+'\n')
