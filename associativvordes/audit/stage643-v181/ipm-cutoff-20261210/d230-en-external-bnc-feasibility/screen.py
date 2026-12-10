"""Find positive named-source inquiries that would change a recorded English comparison."""
import collections,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import recalc
SRC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
def run(c):
 cfg={s:{'category':t} for s,t in c.execute("select id,category from ipm_source where language='en' and available=1")}
 all_rows=[]
 for m,x in c.execute("""select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank'
  and json_extract(payload,'$.language')='en' and json_extract(payload,'$.status')='recorded_competitor_not_strictly_bounded' order by model"""):
  p=json.loads(x); floor=p['representative_F_lower']; arch=c.execute("select payload from stage643_original_cap_model_disposition where model=? and rank_table='stage643_model_rank'",(m,)).fetchall()
  if not floor or len(arch)!=1:continue
  ar={e['candidate']:e for e in json.loads(arch[0][0]).get('external_blocker_source_intervals',[])}
  poss=[]; skip=[]
  for k,ref,original,latest in p['recorded_competitors']:
   if latest<floor:continue
   if k!='external' or ref not in ar:
    skip.append([k,ref,latest,'no exact original source witness']);continue
   row=ar[ref]; src=row['nonpoint_sources']; caps={s:list(e) for s,e in src.items()}
   before=recalc(cfg,caps)[0][1]
   if caps[SRC][1] is not None or abs(before-latest)>1e-8:
    skip.append([k,ref,latest,'BNC already assigned or earlier cap does not reproduce exact live bound']);continue
   left=caps[SRC][0];caps[SRC][1]=left;low=recalc(cfg,caps)[0][1]
   if low>=floor:
    skip.append([k,ref,latest,'BNC alone cannot resolve']);continue
   lo,hi=left,301.
   for _ in range(52):
    mid=(lo+hi)*.5;caps[SRC][1]=mid
    if recalc(cfg,caps)[0][1]>=floor:hi=mid
    else:lo=mid
   poss.append(dict(candidate=ref,prior_upper=latest,threshold_BNC_IPM=round(lo,8),other_score_upper=low,prior_sources=src))
  if poss:all_rows.append(dict(model=m,documented_floor=floor,possible=poss,other_blockers=skip))
 return all_rows
with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
 a=run(c)
print(json.dumps(a,ensure_ascii=False,indent=2,sort_keys=True))
