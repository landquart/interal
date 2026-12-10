"""Verify four positive original BNC preimages; no inferred omission ceilings."""
from pathlib import Path
import collections,json,re,sqlite3,sys,unicodedata
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,need,recalc,RANKS,documented
RAW='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
APP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
SCAN='52163adf26e99de60193887174a0fc1f444a3b0f1555c89658539467e1187795'
SID='en/bnc-clean2.lemmatized_spacy_ipm6.json'
SPECS=(
 ('abstinent','et11:lexeme:11765','ten:en:latin-pivot:abstinens','et11:lexeme:11766','6daa98f96edb09791d441c1228f50c9904fa976fa54dab34fa589c6c6164ae73'),
 ('contactless','et11:lexeme:11442','tag:en:latin-pivot:contactus','et11:lexeme:11432','338da0fda473668e47f59a191d1352ab86421301842c056eae54249abdc15ab6'),
 ('hereditarily','et11:lexeme:5298','hered:en:latin-pivot:hereditas','et11:lexeme:5294','b7b48046ba5f02a39e3aea19ca4caea1c6759608b4c785d4e4b8c06b03a10c30'),
 ('simulated','et11:lexeme:10717','simil:en:latin-pivot:simulo','et11:lexeme:10714','ae6ae74cc36e595556c2d427525e8af01270a3842a46c109a6fbce6771827c8e'),
)
def key(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def source(scan,app):
 need(sha(scan)==SCAN and sha(app)==APP,'approved preimage inputs drift')
 z=json.loads(scan.read_text());need((z['digest'],z['rows'],z['types'],z['total'],z['legacy_denominator'])==(RAW,13183627,363828,104778375,95796123),'raw full wordform corpus lock')
 index=json.loads(app.read_text())
 for w,x in z['results'].items():
  pat=re.compile(x['pattern']); obs=sorted((int(rank),k,v) for rank,a in index.items() for k,v in a.items() if pat.search(key(k)))
  need(not any(key(k)==w for r,k,v in obs),'approved exact form conflict')
  x['approved_broad_matches']=obs
  x['combined_guard_max_IPM']=float(max(Decimal(x['ceiling_IPM']),sum((Decimal(str(t[2])) for t in obs),Decimal(0))))
 return z
def compile(db,src):
 import hashlib
 out=[]
 cfg={s:{'category':t} for s,t in db.execute("select id,category from ipm_source where language='en' and available=1")}
 need(db.execute('select sha256 from ipm_source where id=?',(SID,)).fetchall()==[(APP,)],'approved source authority')
 for word,i,m,w,h in SPECS:
  m='stage643:model:'+m
  mid,sid,p=db.execute('select id,sense_id,payload from membership where lexeme_id=?',(i,)).fetchone()
  z=json.loads(p)
  need(hashlib.sha256(p.encode()).hexdigest()==h and z['documented_model']==m and z['word']==word,'exact morphology scope')
  need(db.execute('select membership_id,model_id from binding where membership_id in (select id from ipm_scope where lexeme_id=?)',(i,)).fetchall()==[(mid,m)],'binding drift')
  need(not db.execute('select scope from direct_preferred_model where lexeme_id=?',(i,)).fetchall(),'unexpected direct preferred model')
  prior=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,SID)).fetchall()
  need(prior==[(0.0,None,None,'unknown_upper')],'source interval prior')
  ipm={s:[lo,hi] for s,lo,hi in db.execute('select source_id,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=?',(i,))}
  F0,_=recalc(cfg,ipm)
  ob=src['results'][word];cap=ob['combined_guard_max_IPM'];need(cap>0 and ob['has_positive_exact_head'],'no absence cutoff')
  ipm[SID]=[0.,cap]; F,cats=recalc(cfg,ipm)
  projections={}
  for t in RANKS:
   rows=db.execute(f"select model,payload from {t} r where exists(select 1 from json_each(r.payload,'$.documented_candidates') where json_extract(value,'$.lexeme')=?)",(i,)).fetchall()
   need(len(rows)==1 and rows[0][0]==m,'rank reuse outside current target')
   q=json.loads(rows[0][1]); b=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0])
   ds={z['lexeme']:z['F'] for z in q['documented_candidates']}
   need(ds[i]==F0 and q['documented_representative'] is None and b['documented_representative'] is None and
        b['recorded_competitors'] and b['strict_recorded_representative'] is None,'prior rank drift')
   ds[i]=F
   bounds,poss,win=documented(ds)
   need(win==w,'not a unique documented winner')
   floor=ds[w][0]; blocked=[z for z in b['recorded_competitors'] if z[-1]>=floor]
   need(blocked,'must retain outer gate')
   projections[t]={'model':m,'winner':win,'floor':floor,'highest_documented_rival_upper':max(v[1] for l,v in ds.items() if l!=w),
                    'documented_model_F':bounds,'coverage_recheck_retained':q['new_or_changed_model_competitor_coverage_requires_recheck'],
                    'overlapping_recorded_competitors':blocked}
  out.append(dict(lexeme=i,word=word,model=m,membership=mid,sense=sid,stem_pattern=ob['pattern'],source_id=SID,
                IPM=[0.,cap],prior_F=F0,F=F,all_sources=ipm,categories=cats,projections=projections))
 return {'schema':'stage643-d226-four-en-native-BNC-envelopes/1','sources':src,'envelopes':out,'global_certified':False,
        'scope':'Only source-mass caps for four raw positive exact targets; three omissions left unchanged, coverage and external competitors preserved.'}
if __name__=='__main__':
 db,scan,app,out=map(Path,sys.argv[1:])
 with ro(db) as c:
  out.write_text(J(compile(c,source(scan,app)))+'\n')
